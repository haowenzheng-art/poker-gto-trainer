"""
Optimized list rendering for large datasets.

This module provides:
- Virtual scrolling for large lists
- Lazy loading of items
- Efficient rendering with caching
- Memory-efficient list models
"""
from typing import List, Optional, Callable, Any
from PyQt6.QtCore import QObject, pyqtSignal, QAbstractItemModel, QModelIndex, Qt
from PyQt6.QtWidgets import QWidget, QListView, QAbstractItemView


class VirtualListModel(QAbstractItemModel):
    """Virtual list model that only loads visible items."""

    def __init__(self, parent: Optional[QObject] = None):
        super().__init__(parent)

        self._total_items = 0
        self._item_provider: Optional[Callable[[int, int], List[Any]]] = None
        self._visible_range = (0, 0)
        self._cache_size = 100  # Cache items outside visible range
        self._item_cache: dict = {}

        # Statistics
        self._cache_hits = 0
        self._cache_misses = 0

    def set_total_items(self, count: int):
        """Set total number of items.

        Args:
            count: Total item count
        """
        self.beginResetModel()
        self._total_items = count
        self._item_cache.clear()
        self.endResetModel()

    def set_item_provider(self, provider: Callable[[int, int], List[Any]]):
        """Set the item provider function.

        Args:
            provider: Function that takes (start, count) and returns items
        """
        self._item_provider = provider

    def set_visible_range(self, start: int, end: int):
        """Update the visible range.

        Args:
            start: Start index
            end: End index (exclusive)
        """
        self._visible_range = (start, end)

    def index(self, row: int, column: int = 0,
              parent: QModelIndex = QModelIndex()) -> QModelIndex:
        """Create a model index."""
        if not self.hasIndex(row, column, parent):
            return QModelIndex()

        return self.createIndex(row, column)

    def parent(self, child: QModelIndex) -> QModelIndex:
        """Get parent index (no parent for list)."""
        return QModelIndex()

    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:
        """Get row count."""
        if parent.isValid():
            return 0
        return self._total_items

    def columnCount(self, parent: QModelIndex = QModelIndex()) -> int:
        """Get column count."""
        return 1

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole):
        """Get data for an index."""
        if not index.isValid():
            return None

        row = index.row()

        # Check cache first
        if row in self._item_cache:
            self._cache_hits += 1
            return self._item_cache[row]

        # Load from provider
        if self._item_provider:
            # Load a batch of items
            start = max(0, row - self._cache_size // 2)
            end = min(self._total_items, row + self._cache_size // 2)

            try:
                items = self._item_provider(start, end - start)
                for i, item in enumerate(items):
                    self._item_cache[start + i] = item

                self._cache_misses += 1
                return self._item_cache.get(row)
            except Exception:
                return None

        return None

    def clear_cache(self):
        """Clear the item cache."""
        self._item_cache.clear()
        self._cache_hits = 0
        self._cache_misses = 0

    def get_cache_stats(self) -> dict:
        """Get cache statistics.

        Returns:
            Dictionary with cache stats
        """
        total = self._cache_hits + self._cache_misses
        hit_rate = self._cache_hits / total if total > 0 else 0

        return {
            "cache_hits": self._cache_hits,
            "cache_misses": self._cache_misses,
            "hit_rate": hit_rate,
            "cached_items": len(self._item_cache),
        }


class VirtualListView(QListView):
    """List view with virtual scrolling."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)

        # Set virtual scrolling
        self.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)

        # Performance optimizations
        self.setUniformItemSizes(True)  # All items have same size
        self.setLayoutMode(QAbstractItemView.LayoutMode.Batched)
        self.setBatchSize(50)  # Render 50 items at a time

        self._model = VirtualListModel()
        self.setModel(self._model)

        # Connect scroll signal
        self.verticalScrollBar().valueChanged.connect(self._on_scroll)

    def set_total_items(self, count: int):
        """Set total number of items.

        Args:
            count: Total item count
        """
        self._model.set_total_items(count)

    def set_item_provider(self, provider: Callable[[int, int], List[Any]]):
        """Set the item provider.

        Args:
            provider: Item provider function
        """
        self._model.set_item_provider(provider)

    def _on_scroll(self, value: int):
        """Handle scroll event.

        Args:
            value: Scroll bar value
        """
        # Calculate visible range
        viewport_height = self.viewport().height()
        item_height = self.sizeHintForRow(0)
        visible_rows = viewport_height / item_height if item_height > 0 else 0

        start = int(value / item_height) if item_height > 0 else 0
        end = min(self._model.rowCount(), start + int(visible_rows) + 10)

        self._model.set_visible_range(start, end)

    def get_cache_stats(self) -> dict:
        """Get cache statistics.

        Returns:
            Cache stats dictionary
        """
        return self._model.get_cache_stats()


class LazyListModel(QAbstractItemModel):
    """Lazy loading model for large datasets."""

    items_loaded = pyqtSignal(int, int)  # start, count

    def __init__(self, parent: Optional[QObject] = None):
        super().__init__(parent)

        self._items: List[Any] = []
        self._loaded_count = 0
        self._total_count = 0
        self._load_batch_size = 50

        self._item_loader: Optional[Callable[[int, int], List[Any]]] = None

    def set_item_loader(self, loader: Callable[[int, int], List[Any]]):
        """Set the item loader function.

        Args:
            loader: Function to load items
        """
        self._item_loader = loader

    def set_total_count(self, count: int):
        """Set total item count.

        Args:
            count: Total count
        """
        self._total_count = count

    def load_more(self):
        """Load more items."""
        if self._loaded_count >= self._total_count:
            return

        start = self._loaded_count
        count = min(self._load_batch_size, self._total_count - start)

        if self._item_loader:
            try:
                new_items = self._item_loader(start, count)

                self.beginInsertRows(QModelIndex(), start, start + count - 1)
                self._items.extend(new_items)
                self._loaded_count += count
                self.endInsertRows()

                self.items_loaded.emit(start, count)
            except Exception:
                pass

    def index(self, row: int, column: int = 0,
              parent: QModelIndex = QModelIndex()) -> QModelIndex:
        """Create model index."""
        if not self.hasIndex(row, column, parent):
            return QModelIndex()

        return self.createIndex(row, column)

    def parent(self, child: QModelIndex) -> QModelIndex:
        """Get parent index."""
        return QModelIndex()

    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:
        """Get row count."""
        if parent.isValid():
            return 0
        return self._total_count

    def columnCount(self, parent: QModelIndex = QModelIndex()) -> int:
        """Get column count."""
        return 1

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole):
        """Get data for index."""
        if not index.isValid():
            return None

        row = index.row()

        if row < len(self._items):
            return self._items[row]

        return None

    def canFetchMore(self, parent: QModelIndex) -> bool:
        """Check if more data can be fetched."""
        if parent.isValid():
            return False
        return self._loaded_count < self._total_count

    def fetchMore(self, parent: QModelIndex):
        """Fetch more data."""
        if not parent.isValid():
            self.load_more()

    def get_loaded_count(self) -> int:
        """Get count of loaded items.

        Returns:
            Number of loaded items
        """
        return self._loaded_count

    def reset(self):
        """Reset the model."""
        self.beginResetModel()
        self._items.clear()
        self._loaded_count = 0
        self.endResetModel()