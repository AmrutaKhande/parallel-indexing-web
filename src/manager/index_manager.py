import threading
from typing import Any, Optional, List, Tuple, Dict
from concurrent.futures import ThreadPoolExecutor
from ..core.base_index import BaseIndex
from ..core.btree import ParallelBTree
from ..core.hash_index import ParallelHashIndex

class ParallelIndexManager:
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super(ParallelIndexManager, cls).__new__(cls)
                cls._instance._initialized = False
            return cls._instance
    
    def __init__(self):
        if not self._initialized:
            self.indexes: Dict[str, BaseIndex] = {}
            self.manager_lock = threading.RLock()
            self.thread_pool = ThreadPoolExecutor(max_workers=8)
            self._initialized = True
    
    def create_index(self, name: str, index_type: str = 'btree', **kwargs) -> BaseIndex:
        with self.manager_lock:
            if name in self.indexes:
                raise ValueError(f"Index '{name}' already exists")
            
            if index_type == 'btree':
                index = ParallelBTree(name, **kwargs)
            elif index_type == 'hash':
                index = ParallelHashIndex(name, **kwargs)
            else:
                raise ValueError(f"Unknown index type: {index_type}")
            
            self.indexes[name] = index
            return index
    
    def get_index(self, name: str) -> Optional[BaseIndex]:
        with self.manager_lock:
            return self.indexes.get(name)
    
    def delete_index(self, name: str) -> bool:
        with self.manager_lock:
            if name in self.indexes:
                del self.indexes[name]
                return True
            return False
    
    def list_indexes(self) -> List[str]:
        with self.manager_lock:
            return list(self.indexes.keys())
    
    def get_all_stats(self) -> Dict[str, Dict]:
        with self.manager_lock:
            return {name: index.get_stats() for name, index in self.indexes.items()}
    
    def batch_insert(self, index_name: str, data: List[Tuple[Any, Any]]) -> List[bool]:
        index = self.get_index(index_name)
        if not index:
            raise ValueError(f"Index '{index_name}' not found")
        
        def insert_single(item):
            key, value = item
            try:
                return index.insert(key, value)
            except Exception as e:
                print(f"Error inserting key {key}: {e}")
                return False
        
        results = list(self.thread_pool.map(insert_single, data))
        return results
    
    def shutdown(self):
        self.thread_pool.shutdown(wait=True)