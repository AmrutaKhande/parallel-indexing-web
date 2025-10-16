import threading
import hashlib
import time
from typing import Any, Optional, List, Dict
from .base_index import BaseIndex, IndexEntry

class ParallelHashIndex(BaseIndex):
    def __init__(self, name: str, initial_size: int = 16, load_factor: float = 0.75):
        super().__init__(name)
        self.size = initial_size
        self.load_factor = load_factor
        self.count = 0
        self.buckets = [[] for _ in range(initial_size)]
        self.bucket_locks = [threading.RLock() for _ in range(initial_size)]
        self.resize_lock = threading.RLock()
    
    def _hash(self, key: Any) -> int:
        key_str = str(key).encode('utf-8')
        return int(hashlib.sha256(key_str).hexdigest()[:8], 16) % self.size
    
    def _get_bucket_and_lock(self, key: Any) -> tuple:
        bucket_index = self._hash(key)
        return self.buckets[bucket_index], self.bucket_locks[bucket_index]
    
    def insert(self, key: Any, value: Any) -> bool:
        start_time = time.time()
        bucket, bucket_lock = self._get_bucket_and_lock(key)
        
        bucket_lock.acquire()
        try:
            for i, (k, entry) in enumerate(bucket):
                if k == key:
                    bucket[i] = (key, IndexEntry(key, value, time.time(), entry.version + 1))
                    self.stats['updates'] += 1
                    self.stats['operation_time'] += time.time() - start_time
                    return True
            
            bucket.append((key, IndexEntry(key, value, time.time())))
            self.count += 1
            self.stats['inserts'] += 1
            self.stats['size'] = self.count
            
            if self.count > self.size * self.load_factor:
                self._resize()
            
            return True
        finally:
            bucket_lock.release()
            self.stats['operation_time'] += time.time() - start_time
    
    def _resize(self):
        if not self.resize_lock.acquire(blocking=False):
            return
        
        try:
            if self.count <= self.size * self.load_factor:
                return
            
            for lock in self.bucket_locks:
                lock.acquire()
            
            try:
                old_buckets = self.buckets
                old_size = self.size
                
                self.size *= 2
                self.buckets = [[] for _ in range(self.size)]
                self.bucket_locks = [threading.RLock() for _ in range(self.size)]
                self.count = 0
                
                for old_bucket in old_buckets:
                    for key, entry in old_bucket:
                        new_bucket_index = self._hash(key)
                        self.buckets[new_bucket_index].append((key, entry))
                        self.count += 1
            finally:
                for lock in self.bucket_locks:
                    lock.release()
        finally:
            self.resize_lock.release()
    
    def get(self, key: Any) -> Optional[Any]:
        start_time = time.time()
        bucket, bucket_lock = self._get_bucket_and_lock(key)
        
        bucket_lock.acquire()
        try:
            for k, entry in bucket:
                if k == key:
                    self.stats['reads'] += 1
                    return entry.value
            self.stats['reads'] += 1
            return None
        finally:
            bucket_lock.release()
            self.stats['operation_time'] += time.time() - start_time
    
    def delete(self, key: Any) -> bool:
        start_time = time.time()
        bucket, bucket_lock = self._get_bucket_and_lock(key)
        
        bucket_lock.acquire()
        try:
            for i, (k, entry) in enumerate(bucket):
                if k == key:
                    del bucket[i]
                    self.count -= 1
                    self.stats['deletes'] += 1
                    self.stats['size'] = self.count
                    return True
            return False
        finally:
            bucket_lock.release()
            self.stats['operation_time'] += time.time() - start_time
    
    def range_query(self, start_key: Any, end_key: Any) -> List[Any]:
        start_time = time.time()
        results = []
        
        for lock in self.bucket_locks:
            lock.acquire()
        
        try:
            for bucket in self.buckets:
                for key, entry in bucket:
                    if start_key <= key <= end_key:
                        results.append(entry.value)
            return results
        finally:
            for lock in self.bucket_locks:
                lock.release()
            self.stats['operation_time'] += time.time() - start_time
    
    def scan(self) -> List[Any]:
        start_time = time.time()
        results = []
        
        for lock in self.bucket_locks:
            lock.acquire()
        
        try:
            for bucket in self.buckets:
                for key, entry in bucket:
                    results.append(entry.value)
            return results
        finally:
            for lock in self.bucket_locks:
                lock.release()
            self.stats['operation_time'] += time.time() - start_time
    
    def visualize_structure(self) -> Dict:
        """Generate visualization data for the Hash Index"""
        bucket_data = []
        total_entries = 0
        max_chain_length = 0
        
        for lock in self.bucket_locks:
            lock.acquire()
        
        try:
            for i, bucket in enumerate(self.buckets):
                chain_length = len(bucket)
                total_entries += chain_length
                max_chain_length = max(max_chain_length, chain_length)
                bucket_data.append({
                    'bucket_index': i,
                    'chain_length': chain_length,
                    'keys': [str(k) for k, _ in bucket[:5]],  # Show first 5 keys
                    'is_collision': chain_length > 1
                })
            
            return {
                'type': 'hash',
                'size': self.size,
                'load_factor': self.load_factor,
                'current_load': self.count / self.size,
                'buckets': bucket_data,
                'max_chain_length': max_chain_length,
                'average_chain_length': total_entries / len(self.buckets) if self.buckets else 0,
                'stats': self.get_stats()
            }
        finally:
            for lock in self.bucket_locks:
                lock.release()