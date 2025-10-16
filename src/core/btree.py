import threading
import time
from typing import Any, Optional, List, Dict
from .base_index import BaseIndex, IndexEntry

class BTreeNode:
    def __init__(self, leaf: bool = False):
        self.keys = []
        self.values = []
        self.children = []
        self.leaf = leaf
        self.lock = threading.RLock()
    
    def to_dict(self):
        return {
            'keys': self.keys,
            'is_leaf': self.leaf,
            'children_count': len(self.children),
            'values_count': len(self.values)
        }

class ParallelBTree(BaseIndex):
    def __init__(self, name: str, degree: int = 3):
        super().__init__(name)
        self.degree = degree
        self.root = BTreeNode(leaf=True)
        self.min_keys = degree - 1
        self.max_keys = 2 * degree - 1
    
    def insert(self, key: Any, value: Any) -> bool:
        start_time = time.time()
        self._acquire_lock()
        try:
            root = self.root
            if len(root.keys) == self.max_keys:
                new_root = BTreeNode()
                new_root.children.append(self.root)
                self._split_child(new_root, 0)
                self.root = new_root
                self._insert_non_full(new_root, key, value)
            else:
                self._insert_non_full(root, key, value)
            
            self.stats['inserts'] += 1
            self.stats['size'] += 1
            return True
        finally:
            self._release_lock()
            self.stats['operation_time'] += time.time() - start_time
    
    def _insert_non_full(self, node: BTreeNode, key: Any, value: Any):
        i = len(node.keys) - 1
        
        if node.leaf:
            while i >= 0 and key < node.keys[i]:
                i -= 1
            
            if i >= 0 and node.keys[i] == key:
                node.values[i] = IndexEntry(key, value, time.time(), node.values[i].version + 1)
                self.stats['updates'] += 1
            else:
                node.keys.insert(i + 1, key)
                node.values.insert(i + 1, IndexEntry(key, value, time.time()))
        else:
            while i >= 0 and key < node.keys[i]:
                i -= 1
            i += 1
            
            child = node.children[i]
            child.lock.acquire()
            try:
                if len(child.keys) == self.max_keys:
                    self._split_child(node, i)
                    if key > node.keys[i]:
                        i += 1
                        child = node.children[i]
                        child.lock.acquire()
                self._insert_non_full(child, key, value)
            finally:
                child.lock.release()
    
    def _split_child(self, parent: BTreeNode, index: int):
        child = parent.children[index]
        new_node = BTreeNode(leaf=child.leaf)
        
        mid = self.degree - 1
        mid_key = child.keys[mid]
        mid_value = child.values[mid]
        
        new_node.keys = child.keys[mid + 1:]
        new_node.values = child.values[mid + 1:]
        child.keys = child.keys[:mid]
        child.values = child.values[:mid]
        
        if not child.leaf:
            new_node.children = child.children[mid + 1:]
            child.children = child.children[:mid + 1]
        
        parent.keys.insert(index, mid_key)
        parent.values.insert(index, mid_value)
        parent.children.insert(index + 1, new_node)
    
    def get(self, key: Any) -> Optional[Any]:
        start_time = time.time()
        self._acquire_lock()
        try:
            result = self._search(self.root, key)
            self.stats['reads'] += 1
            return result.value if result else None
        finally:
            self._release_lock()
            self.stats['operation_time'] += time.time() - start_time
    
    def _search(self, node: BTreeNode, key: Any) -> Optional[IndexEntry]:
        i = 0
        while i < len(node.keys) and key > node.keys[i]:
            i += 1
        
        if i < len(node.keys) and key == node.keys[i]:
            return node.values[i]
        
        if node.leaf:
            return None
        
        if i < len(node.children):
            node.children[i].lock.acquire()
            try:
                return self._search(node.children[i], key)
            finally:
                node.children[i].lock.release()
        return None
    
    def range_query(self, start_key: Any, end_key: Any) -> List[Any]:
        start_time = time.time()
        self._acquire_lock()
        try:
            results = []
            self._range_search(self.root, start_key, end_key, results)
            return [entry.value for entry in results]
        finally:
            self._release_lock()
            self.stats['operation_time'] += time.time() - start_time
    
    def _range_search(self, node: BTreeNode, start: Any, end: Any, results: List[IndexEntry]):
        i = 0
        while i < len(node.keys) and node.keys[i] < start:
            i += 1
        
        while i < len(node.keys) and node.keys[i] <= end:
            results.append(node.values[i])
            i += 1
        
        if not node.leaf:
            for j in range(len(node.children)):
                if j >= i - 1 or j < i + 1:
                    node.children[j].lock.acquire()
                    try:
                        self._range_search(node.children[j], start, end, results)
                    finally:
                        node.children[j].lock.release()
    
    def delete(self, key: Any) -> bool:
        start_time = time.time()
        self._acquire_lock()
        try:
            result = self._delete(self.root, key)
            if result:
                self.stats['deletes'] += 1
                self.stats['size'] -= 1
            return result
        finally:
            self._release_lock()
            self.stats['operation_time'] += time.time() - start_time
    
    def _delete(self, node: BTreeNode, key: Any) -> bool:
        try:
            if node.leaf:
                for i, k in enumerate(node.keys):
                    if k == key:
                        node.keys.pop(i)
                        node.values.pop(i)
                        return True
                return False
            else:
                i = 0
                while i < len(node.keys) and key > node.keys[i]:
                    i += 1
                
                if i < len(node.children):
                    node.children[i].lock.acquire()
                    try:
                        return self._delete(node.children[i], key)
                    finally:
                        node.children[i].lock.release()
                return False
        except Exception as e:
            print(f"Error during deletion: {e}")
            return False
    
    def scan(self) -> List[Any]:
        start_time = time.time()
        self._acquire_lock()
        try:
            results = []
            self._in_order_traversal(self.root, results)
            return [entry.value for entry in results]
        finally:
            self._release_lock()
            self.stats['operation_time'] += time.time() - start_time
    
    def _in_order_traversal(self, node: BTreeNode, results: List[IndexEntry]):
        for i in range(len(node.keys)):
            if not node.leaf and i < len(node.children):
                node.children[i].lock.acquire()
                try:
                    self._in_order_traversal(node.children[i], results)
                finally:
                    node.children[i].lock.release()
            results.append(node.values[i])
        
        if not node.leaf and len(node.children) > len(node.keys):
            node.children[-1].lock.acquire()
            try:
                self._in_order_traversal(node.children[-1], results)
            finally:
                node.children[-1].lock.release()
    
    def visualize_structure(self) -> Dict:
        """Generate visualization data for the B-Tree"""
        def traverse_node(node: BTreeNode, level: int = 0):
            if not node:
                return None
            
            node_data = {
                'level': level,
                'keys': node.keys,
                'is_leaf': node.leaf,
                'children': []
            }
            
            if not node.leaf:
                for child in node.children:
                    child.lock.acquire()
                    try:
                        child_data = traverse_node(child, level + 1)
                        if child_data:
                            node_data['children'].append(child_data)
                    finally:
                        child.lock.release()
            
            return node_data
        
        self._acquire_lock()
        try:
            tree_structure = traverse_node(self.root)
            return {
                'type': 'btree',
                'degree': self.degree,
                'structure': tree_structure,
                'stats': self.get_stats()
            }
        finally:
            self._release_lock()