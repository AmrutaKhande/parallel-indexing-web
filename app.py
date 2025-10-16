from flask import Flask, request, jsonify
import threading
import time

app = Flask(__name__)

class SimpleIndex:
    def __init__(self, name, index_type):
        self.name = name
        self.index_type = index_type
        self.data = {}
        self.lock = threading.RLock()
        self.stats = {
            'inserts': 0,
            'reads': 0,
            'deletes': 0,
            'size': 0,
            'created_at': time.time()
        }
    
    def insert(self, key, value):
        with self.lock:
            self.data[key] = value
            self.stats['inserts'] += 1
            self.stats['size'] = len(self.data)
            return True
    
    def get(self, key):
        with self.lock:
            value = self.data.get(key)
            self.stats['reads'] += 1
            return value
    
    def delete(self, key):
        with self.lock:
            if key in self.data:
                del self.data[key]
                self.stats['deletes'] += 1
                self.stats['size'] = len(self.data)
                return True
            return False
    
    def range_query(self, start_key, end_key):
        with self.lock:
            results = []
            for key, value in self.data.items():
                if start_key <= key <= end_key:
                    results.append(value)
            return results
    
    def get_stats(self):
        return self.stats.copy()
    
    def get_all_data(self):
        with self.lock:
            return [{'key': k, 'value': v} for k, v in self.data.items()]

class IndexManager:
    def __init__(self):
        self.indexes = {}
        self.lock = threading.RLock()
    
    def create_index(self, name, index_type='btree'):
        with self.lock:
            if name in self.indexes:
                return None
            index = SimpleIndex(name, index_type)
            self.indexes[name] = index
            return index
    
    def get_index(self, name):
        return self.indexes.get(name)
    
    def list_indexes(self):
        return list(self.indexes.keys())
    
    def get_all_stats(self):
        return {name: index.get_stats() for name, index in self.indexes.items()}

index_manager = IndexManager()

@app.route('/')
def home():
    return '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Parallel Indexing System</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <style>
        body { 
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
        }
        .container {
            max-width: 1200px;
        }
        .card {
            border: none;
            border-radius: 15px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.2);
            margin-bottom: 20px;
            transition: transform 0.3s ease;
        }
        .card:hover {
            transform: translateY(-5px);
        }
        .jumbotron {
            background: rgba(255,255,255,0.95);
            border-radius: 20px;
            padding: 3rem;
            text-align: center;
            margin-bottom: 30px;
        }
        .stat-card {
            background: white;
            border-radius: 10px;
            padding: 15px;
            text-align: center;
            margin: 5px;
        }
        .stat-card h3 {
            color: #333;
            margin: 0;
            font-weight: bold;
        }
        .btn {
            border-radius: 8px;
            font-weight: 600;
            transition: all 0.3s ease;
        }
        .btn:hover {
            transform: scale(1.05);
        }
        .operation-result {
            max-height: 300px;
            overflow-y: auto;
            border-radius: 10px;
        }
        .data-item {
            background: #f8f9fa;
            border-radius: 5px;
            padding: 8px;
            margin: 5px 0;
            border-left: 4px solid #007bff;
        }
        .input-highlight {
            transition: all 0.3s ease;
        }
        .input-highlight:focus {
            border-color: #007bff;
            box-shadow: 0 0 0 0.2rem rgba(0, 123, 255, 0.25);
            transform: scale(1.02);
        }
        .clear-animation {
            animation: clearField 0.5s ease;
        }
        @keyframes clearField {
            0% { background-color: #e8f4fd; }
            100% { background-color: white; }
        }
    </style>
</head>
<body>
    <div class="container">
        <!-- Header -->
        <div class="jumbotron">
            <h1 class="display-4">🚀 Parallel Indexing System</h1>
            <p class="lead">High-performance, thread-safe indexing demonstration</p>
            <div class="row mt-4">
                <div class="col-md-3">
                    <div class="stat-card">
                        <h3 id="total-indexes">0</h3>
                        <small>Active Indexes</small>
                    </div>
                </div>
                <div class="col-md-3">
                    <div class="stat-card">
                        <h3 id="total-operations">0</h3>
                        <small>Total Operations</small>
                    </div>
                </div>
                <div class="col-md-3">
                    <div class="stat-card">
                        <h3 id="total-inserts">0</h3>
                        <small>Inserts</small>
                    </div>
                </div>
                <div class="col-md-3">
                    <div class="stat-card">
                        <h3 id="total-reads">0</h3>
                        <small>Reads</small>
                    </div>
                </div>
            </div>
        </div>

        <div class="row">
            <!-- Left Column - Controls -->
            <div class="col-md-4">
                <!-- Index Creation -->
                <div class="card">
                    <div class="card-header bg-primary text-white">
                        <h5 class="mb-0">📁 Create Index</h5>
                    </div>
                    <div class="card-body">
                        <div class="mb-3">
                            <label class="form-label">Index Name</label>
                            <input type="text" id="index-name" class="form-control input-highlight" value="my_index" placeholder="Enter index name">
                        </div>
                        <div class="mb-3">
                            <label class="form-label">Index Type</label>
                            <select id="index-type" class="form-select input-highlight">
                                <option value="btree">B-Tree Index</option>
                                <option value="hash">Hash Index</option>
                            </select>
                        </div>
                        <button class="btn btn-primary w-100" onclick="createIndex()">
                            🎯 Create Index
                        </button>
                    </div>
                </div>

                <!-- Data Operations -->
                <div class="card">
                    <div class="card-header bg-success text-white">
                        <h5 class="mb-0">⚡ Data Operations</h5>
                    </div>
                    <div class="card-body">
                        <!-- Insert -->
                        <div class="mb-3">
                            <label class="form-label">Insert Data</label>
                            <input type="number" id="insert-key" class="form-control mb-2 input-highlight" placeholder="Key (number)">
                            <input type="text" id="insert-value" class="form-control mb-2 input-highlight" placeholder="Value">
                            <button class="btn btn-success w-100" onclick="insertData()">
                                ➕ Insert
                            </button>
                        </div>

                        <!-- Search -->
                        <div class="mb-3">
                            <label class="form-label">Search Data</label>
                            <input type="number" id="search-key" class="form-control mb-2 input-highlight" placeholder="Key to search">
                            <button class="btn btn-info w-100" onclick="searchData()">
                                🔍 Search
                            </button>
                        </div>

                        <!-- Delete -->
                        <div class="mb-3">
                            <label class="form-label">Delete Data</label>
                            <input type="number" id="delete-key" class="form-control mb-2 input-highlight" placeholder="Key to delete">
                            <button class="btn btn-danger w-100" onclick="deleteData()">
                                🗑️ Delete
                            </button>
                        </div>

                        <!-- Range Query -->
                        <div class="mb-3">
                            <label class="form-label">Range Query</label>
                            <div class="row">
                                <div class="col">
                                    <input type="number" id="range-start" class="form-control input-highlight" placeholder="Start">
                                </div>
                                <div class="col">
                                    <input type="number" id="range-end" class="form-control input-highlight" placeholder="End">
                                </div>
                            </div>
                            <button class="btn btn-warning w-100 mt-2" onclick="rangeQuery()">
                                📊 Range Query
                            </button>
                        </div>

                        <!-- Clear All Button -->
                        <div class="mb-3">
                            <button class="btn btn-outline-secondary w-100" onclick="clearAllFields()">
                                🧹 Clear All Inputs
                            </button>
                        </div>
                    </div>
                </div>
            </div>

            <!-- Right Column - Results -->
            <div class="col-md-8">
                <!-- Statistics -->
                <div class="card">
                    <div class="card-header bg-info text-white">
                        <h5 class="mb-0">📈 Current Index Statistics</h5>
                    </div>
                    <div class="card-body">
                        <div id="current-stats">
                            <p class="text-muted text-center">No active index selected</p>
                        </div>
                    </div>
                </div>

                <!-- Operation Results -->
                <div class="card">
                    <div class="card-header bg-warning text-dark">
                        <h5 class="mb-0">📝 Operation Results</h5>
                    </div>
                    <div class="card-body">
                        <div id="operation-results" class="operation-result">
                            <p class="text-muted text-center">Operations will appear here</p>
                        </div>
                    </div>
                </div>

                <!-- Data View -->
                <div class="card">
                    <div class="card-header bg-secondary text-white">
                        <h5 class="mb-0">👁️ Data View</h5>
                    </div>
                    <div class="card-body">
                        <div id="data-view">
                            <p class="text-muted text-center">No data to display</p>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <script>
        let currentIndex = null;

        // Function to clear a field with animation
        function clearField(fieldId) {
            const field = document.getElementById(fieldId);
            if (field) {
                field.classList.add('clear-animation');
                field.value = '';
                setTimeout(() => {
                    field.classList.remove('clear-animation');
                }, 500);
            }
        }

        // Function to clear all input fields
        function clearAllFields() {
            // Clear all input fields
            clearField('insert-key');
            clearField('insert-value');
            clearField('search-key');
            clearField('delete-key');
            clearField('range-start');
            clearField('range-end');
            
            addResult('info', '🧹 All input fields cleared');
        }

        // Function to clear fields after successful operation
        function clearOperationFields(operationType) {
            switch(operationType) {
                case 'insert':
                    clearField('insert-key');
                    clearField('insert-value');
                    break;
                case 'search':
                    clearField('search-key');
                    break;
                case 'delete':
                    clearField('delete-key');
                    break;
                case 'range':
                    clearField('range-start');
                    clearField('range-end');
                    break;
                case 'create':
                    clearField('index-name');
                    break;
            }
        }

        // Create index
        function createIndex() {
            const name = document.getElementById('index-name').value;
            const type = document.getElementById('index-type').value;
            
            if (!name) {
                addResult('error', '❌ Please enter an index name');
                document.getElementById('index-name').focus();
                return;
            }

            fetch('/api/index/create', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({name: name, type: type})
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    currentIndex = name;
                    addResult('success', `✅ ${type.toUpperCase()} index "${name}" created successfully`);
                    clearOperationFields('create');
                    updateAllStats();
                    updateDataView();
                    // Auto-focus on first operation field
                    document.getElementById('insert-key').focus();
                } else {
                    addResult('error', `❌ ${data.message}`);
                    document.getElementById('index-name').focus();
                }
            })
            .catch(error => {
                addResult('error', `❌ Error: ${error.message}`);
            });
        }

        // Insert data
        function insertData() {
            if (!currentIndex) {
                addResult('error', '❌ Please create an index first');
                document.getElementById('index-name').focus();
                return;
            }

            const key = parseInt(document.getElementById('insert-key').value);
            const value = document.getElementById('insert-value').value;

            if (isNaN(key) || !value) {
                addResult('error', '❌ Please enter valid key (number) and value');
                if (isNaN(key)) {
                    document.getElementById('insert-key').focus();
                } else {
                    document.getElementById('insert-value').focus();
                }
                return;
            }

            fetch(`/api/index/${currentIndex}/insert`, {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({key: key, value: value})
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    addResult('success', `✅ Inserted key ${key} with value: "${value}"`);
                    clearOperationFields('insert');
                    updateAllStats();
                    updateDataView();
                    // Auto-focus back to insert key for quick next entry
                    document.getElementById('insert-key').focus();
                } else {
                    addResult('error', `❌ ${data.message}`);
                }
            });
        }

        // Search data
        function searchData() {
            if (!currentIndex) {
                addResult('error', '❌ Please create an index first');
                document.getElementById('index-name').focus();
                return;
            }

            const key = parseInt(document.getElementById('search-key').value);

            if (isNaN(key)) {
                addResult('error', '❌ Please enter a valid key (number)');
                document.getElementById('search-key').focus();
                return;
            }

            fetch(`/api/index/${currentIndex}/get`, {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({key: key})
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    if (data.value !== null) {
                        addResult('success', `🔍 Found key ${key}: ${data.value}`);
                    } else {
                        addResult('warning', `⚠️ Key ${key} not found`);
                    }
                    clearOperationFields('search');
                    updateAllStats();
                    // Auto-focus back to search key for next search
                    document.getElementById('search-key').focus();
                } else {
                    addResult('error', `❌ ${data.message}`);
                }
            });
        }

        // Delete data
        function deleteData() {
            if (!currentIndex) {
                addResult('error', '❌ Please create an index first');
                document.getElementById('index-name').focus();
                return;
            }

            const key = parseInt(document.getElementById('delete-key').value);

            if (isNaN(key)) {
                addResult('error', '❌ Please enter a valid key (number)');
                document.getElementById('delete-key').focus();
                return;
            }

            fetch(`/api/index/${currentIndex}/delete`, {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({key: key})
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    addResult('success', `🗑️ Deleted key ${key}`);
                    clearOperationFields('delete');
                    updateAllStats();
                    updateDataView();
                    // Auto-focus back to delete key for next deletion
                    document.getElementById('delete-key').focus();
                } else {
                    addResult('error', `❌ ${data.message}`);
                }
            });
        }

        // Range query
        function rangeQuery() {
            if (!currentIndex) {
                addResult('error', '❌ Please create an index first');
                document.getElementById('index-name').focus();
                return;
            }

            const start = parseInt(document.getElementById('range-start').value);
            const end = parseInt(document.getElementById('range-end').value);

            if (isNaN(start) || isNaN(end)) {
                addResult('error', '❌ Please enter valid range values');
                if (isNaN(start)) {
                    document.getElementById('range-start').focus();
                } else {
                    document.getElementById('range-end').focus();
                }
                return;
            }

            fetch(`/api/index/${currentIndex}/range`, {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({start_key: start, end_key: end})
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    if (data.results.length > 0) {
                        addResult('success', `📊 Range query [${start}-${end}] found ${data.results.length} results`);
                        // Show first few results
                        const preview = data.results.slice(0, 3).map(v => `"${v}"`).join(', ');
                        if (data.results.length > 3) {
                            addResult('info', `📋 Results: ${preview}... and ${data.results.length - 3} more`);
                        } else {
                            addResult('info', `📋 Results: ${preview}`);
                        }
                    } else {
                        addResult('warning', `⚠️ No results found in range [${start}-${end}]`);
                    }
                    clearOperationFields('range');
                    updateAllStats();
                    // Auto-focus back to range start for next query
                    document.getElementById('range-start').focus();
                } else {
                    addResult('error', `❌ ${data.message}`);
                }
            });
        }

        // Update statistics
        function updateAllStats() {
            // Update global stats
            fetch('/api/index/list')
                .then(response => response.json())
                .then(data => {
                    let totalInserts = 0;
                    let totalReads = 0;
                    let totalOperations = 0;

                    Object.values(data.stats).forEach(stats => {
                        totalInserts += stats.inserts || 0;
                        totalReads += stats.reads || 0;
                        totalOperations += (stats.inserts || 0) + (stats.reads || 0) + (stats.deletes || 0);
                    });

                    document.getElementById('total-indexes').textContent = data.indexes.length;
                    document.getElementById('total-operations').textContent = totalOperations;
                    document.getElementById('total-inserts').textContent = totalInserts;
                    document.getElementById('total-reads').textContent = totalReads;

                    // Update current index stats
                    if (currentIndex && data.stats[currentIndex]) {
                        const stats = data.stats[currentIndex];
                        document.getElementById('current-stats').innerHTML = `
                            <div class="row text-center">
                                <div class="col-md-3">
                                    <div class="stat-card">
                                        <h3>${stats.size}</h3>
                                        <small>Size</small>
                                    </div>
                                </div>
                                <div class="col-md-3">
                                    <div class="stat-card">
                                        <h3>${stats.inserts}</h3>
                                        <small>Inserts</small>
                                    </div>
                                </div>
                                <div class="col-md-3">
                                    <div class="stat-card">
                                        <h3>${stats.reads}</h3>
                                        <small>Reads</small>
                                    </div>
                                </div>
                                <div class="col-md-3">
                                    <div class="stat-card">
                                        <h3>${stats.deletes}</h3>
                                        <small>Deletes</small>
                                    </div>
                                </div>
                            </div>
                        `;
                    }
                });
        }

        // Update data view
        function updateDataView() {
            if (!currentIndex) return;

            fetch(`/api/index/${currentIndex}/data`)
                .then(response => response.json())
                .then(data => {
                    if (data.success) {
                        const items = data.data;
                        if (items.length === 0) {
                            document.getElementById('data-view').innerHTML = '<p class="text-muted text-center">No data stored</p>';
                            return;
                        }

                        let html = '<div class="small">';
                        items.slice(0, 10).forEach(item => {
                            html += `
                                <div class="data-item">
                                    <strong>${item.key}:</strong> ${item.value}
                                </div>
                            `;
                        });
                        if (items.length > 10) {
                            html += `<div class="text-center text-muted mt-2">... and ${items.length - 10} more items</div>`;
                        }
                        html += '</div>';
                        document.getElementById('data-view').innerHTML = html;
                    }
                });
        }

        // Add operation result
        function addResult(type, message) {
            const results = document.getElementById('operation-results');
            const alertClass = type === 'success' ? 'alert-success' : 
                             type === 'error' ? 'alert-danger' : 
                             type === 'warning' ? 'alert-warning' : 'alert-info';
            
            const resultHtml = `
                <div class="alert ${alertClass} alert-dismissible fade show" role="alert">
                    <small>${new Date().toLocaleTimeString()}: ${message}</small>
                    <button type="button" class="btn-close btn-sm" data-bs-dismiss="alert"></button>
                </div>
            `;
            
            results.innerHTML = resultHtml + results.innerHTML;
            
            // Auto-scroll to top
            results.scrollTop = 0;
        }

        // Keyboard shortcuts
        document.addEventListener('keydown', function(e) {
            // Enter key to submit forms
            if (e.key === 'Enter') {
                const focused = document.activeElement;
                if (focused.id === 'insert-key' || focused.id === 'insert-value') {
                    insertData();
                } else if (focused.id === 'search-key') {
                    searchData();
                } else if (focused.id === 'delete-key') {
                    deleteData();
                } else if (focused.id === 'range-start' || focused.id === 'range-end') {
                    rangeQuery();
                } else if (focused.id === 'index-name') {
                    createIndex();
                }
            }
            
            // Escape key to clear current field
            if (e.key === 'Escape') {
                const focused = document.activeElement;
                if (focused && focused.value) {
                    focused.value = '';
                    focused.classList.add('clear-animation');
                    setTimeout(() => {
                        focused.classList.remove('clear-animation');
                    }, 500);
                }
            }
            
            // Ctrl + L to clear all fields
            if (e.ctrlKey && e.key === 'l') {
                e.preventDefault();
                clearAllFields();
            }
        });

        // Initialize
        document.addEventListener('DOMContentLoaded', function() {
            updateAllStats();
            // Auto-focus on index name field when page loads
            document.getElementById('index-name').focus();
        });
    </script>
</body>
</html>
'''


# API Routes
@app.route('/api/index/create', methods=['POST'])
def api_create_index():
    data = request.json
    name = data.get('name')
    index_type = data.get('type', 'btree')
    
    index = index_manager.create_index(name, index_type)
    if index:
        return jsonify({
            'success': True, 
            'message': f'Index {name} created successfully',
            'index': index.get_stats()
        })
    else:
        return jsonify({
            'success': False, 
            'message': f'Index {name} already exists'
        })

@app.route('/api/index/<name>/insert', methods=['POST'])
def api_insert_data(name):
    data = request.json
    key = data.get('key')
    value = data.get('value')
    
    index = index_manager.get_index(name)
    if not index:
        return jsonify({'success': False, 'message': 'Index not found'}), 404
    
    try:
        success = index.insert(key, value)
        return jsonify({
            'success': success, 
            'stats': index.get_stats()
        })
    except Exception as e:
        return jsonify({
            'success': False, 
            'message': str(e)
        }), 400

@app.route('/api/index/<name>/get', methods=['POST'])
def api_get_data(name):
    data = request.json
    key = data.get('key')
    
    index = index_manager.get_index(name)
    if not index:
        return jsonify({'success': False, 'message': 'Index not found'}), 404
    
    try:
        value = index.get(key)
        return jsonify({
            'success': True, 
            'value': value,
            'stats': index.get_stats()
        })
    except Exception as e:
        return jsonify({
            'success': False, 
            'message': str(e)
        }), 400

@app.route('/api/index/<name>/delete', methods=['POST'])
def api_delete_data(name):
    data = request.json
    key = data.get('key')
    
    index = index_manager.get_index(name)
    if not index:
        return jsonify({'success': False, 'message': 'Index not found'}), 404
    
    try:
        success = index.delete(key)
        return jsonify({
            'success': success, 
            'stats': index.get_stats()
        })
    except Exception as e:
        return jsonify({
            'success': False, 
            'message': str(e)
        }), 400

@app.route('/api/index/<name>/range', methods=['POST'])
def api_range_query(name):
    data = request.json
    start_key = data.get('start_key')
    end_key = data.get('end_key')
    
    index = index_manager.get_index(name)
    if not index:
        return jsonify({'success': False, 'message': 'Index not found'}), 404
    
    try:
        results = index.range_query(start_key, end_key)
        return jsonify({
            'success': True, 
            'results': results,
            'count': len(results),
            'stats': index.get_stats()
        })
    except Exception as e:
        return jsonify({
            'success': False, 
            'message': str(e)
        }), 400

@app.route('/api/index/<name>/data', methods=['GET'])
def api_get_all_data(name):
    index = index_manager.get_index(name)
    if not index:
        return jsonify({'success': False, 'message': 'Index not found'}), 404
    
    try:
        data = index.get_all_data()
        return jsonify({
            'success': True, 
            'data': data
        })
    except Exception as e:
        return jsonify({
            'success': False, 
            'message': str(e)
        }), 400

@app.route('/api/index/list', methods=['GET'])
def api_list_indexes():
    indexes = index_manager.list_indexes()
    stats = index_manager.get_all_stats()
    return jsonify({
        'indexes': indexes, 
        'stats': stats
    })

if __name__ == '__main__':
    print("🚀 Starting Parallel Indexing System...")
    print("📧 Open your browser and go to: http://localhost:5000")
    print("⏹️  Press Ctrl+C to stop the server")
    print("\n🎮 NEW FEATURES:")
    print("   • Auto-clear input fields after operations")
    print("   • Keyboard shortcuts (Enter to submit, Escape to clear)")
    print("   • Auto-focus on next field")
    print("   • Clear animation effects")
    print("   • One-click clear all button")
    app.run(debug=True, host='0.0.0.0', port=5000)