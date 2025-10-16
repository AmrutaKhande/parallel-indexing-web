import threading
import time
from abc import ABC, abstractmethod
from typing import Any, Optional, List, Dict
from dataclasses import dataclass, asdict
import json

@dataclass
class IndexEntry:
    key: Any
    value: Any
    timestamp: float
    version: int = 1

    def to_dict(self):
        return asdict(self)

class BaseIndex(ABC):
    def __init__(self, name: str):
        self.name = name
        self.lock = threading.RLock()
        self.stats = {
            'inserts': 0,
            'reads': 0,
            'updates': 0,
            'deletes': 0,
            'lock_wait_time': 0.0,
            'operation_time': 0.0,
            'size': 0
        }
        self.created_at = time.time()
    
    @abstractmethod
    def insert(self, key: Any, value: Any) -> bool:
        pass
    
    @abstractmethod
    def get(self, key: Any) -> Optional[Any]:
        pass
    
    @abstractmethod
    def delete(self, key: Any) -> bool:
        pass
    
    @abstractmethod
    def range_query(self, start_key: Any, end_key: Any) -> List[Any]:
        pass
    
    @abstractmethod
    def scan(self) -> List[Any]:
        pass
    
    def _acquire_lock(self) -> float:
        start_time = time.time()
        self.lock.acquire()
        wait_time = time.time() - start_time
        self.stats['lock_wait_time'] += wait_time
        return wait_time
    
    def _release_lock(self):
        self.lock.release()
    
    def get_stats(self) -> Dict:
        stats = self.stats.copy()
        stats['created_at'] = self.created_at
        stats['name'] = self.name
        return stats
    
    def reset_stats(self):
        self.stats = {k: 0 for k in self.stats}
    
    def to_json(self):
        return json.dumps(self.get_stats(), default=str)
    
    def visualize_structure(self) -> Dict:
        return {"message": "Visualization not implemented for this index type"}