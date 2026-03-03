"""
Mini Task Manager - Single file Flask app
Requisitos mínimos para empezar:
    pip install flask
    pip install flasgger
Ejecutar:
    python app_simple.py
"""
from flask import Flask, g, jsonify, request, render_template_string
import sqlite3
from datetime import datetime
import os
from flasgger import Swagger

DB_PATH = "tasks.db"
app = Flask(__name__)
swagger = Swagger(app)

########## Database helpers ##########
def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DB_PATH)
        db.row_factory = sqlite3.Row
    return db

@app.teardown_appcontext
def close_connection(exc):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

########## Database initialization ##########
def init_db():
    db = get_db()
    db.execute("""
    CREATE TABLE IF NOT EXISTS tasks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        description TEXT,
        status TEXT DEFAULT 'pending',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
    db.commit()

########## API ##########
# GET all tasks
@app.route("/api/tasks", methods=["GET"])
def list_tasks():
    """
    Listar todas las tareas
    ---
    tags:
      - Tasks
    responses:
      200:
        description: Lista de tareas
        schema:
          type: array
          items:
            type: object
            properties:
              id:
                type: integer
              title:
                type: string
              description:
                type: string
              status:
                type: string
                enum: [pending, completed]
              created_at:
                type: string
                format: date-time
              updated_at:
                type: string
                format: date-time
    """    
    rows = get_db().execute("SELECT * FROM tasks ORDER BY created_at DESC").fetchall()
    tasks = [dict(row) for row in rows]
    return jsonify(tasks)

# GET single task
@app.route("/api/tasks/<int:task_id>", methods=["GET"])
def get_task(task_id):
    """
    Obtener una tarea por ID
    ---
    tags:
      - Tasks
    parameters:
      - in: path
        name: task_id
        type: integer
        required: true
        description: ID de la tarea
    responses:
      200:
        description: Tarea encontrada
        schema:
          type: object
      404:
        description: Task not found
    """
    row = get_db().execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
    if not row:
        return jsonify({"error": "Task not found"}), 404
    return jsonify(dict(row))

# POST create task
@app.route("/api/tasks", methods=["POST"])
def create_task():
    """
    Crear una nueva tarea
    ---
    tags:
      - Tasks
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - title
          properties:
            title:
              type: string
              example: Comprar leche
            description:
              type: string
              example: Ir al supermercado
            status:
              type: string
              enum: [pending, completed]
              example: pending
    responses:
      201:
        description: Tarea creada correctamente
        schema:
          type: object
      400:
        description: Title is required
    """
    data = request.get_json() or {}
    title = data.get("title")
    
    if not title:
        return jsonify({"error": "Title is required"}), 400
    
    db = get_db()
    cur = db.execute(
        "INSERT INTO tasks (title, description, status) VALUES (?, ?, ?)",
        (title, data.get("description", ""), data.get("status", "pending"))
    )
    db.commit()
    
    row = db.execute("SELECT * FROM tasks WHERE id=?", (cur.lastrowid,)).fetchone()
    return jsonify(dict(row)), 201

# PUT update task
@app.route("/api/tasks/<int:task_id>", methods=["PUT"])
def update_task(task_id):
    """
    Actualizar una tarea existente
    ---
    tags:
      - Tasks
    parameters:
      - in: path
        name: task_id
        type: integer
        required: true
        description: ID de la tarea
      - in: body
        name: body
        schema:
          type: object
          properties:
            title:
              type: string
            description:
              type: string
            status:
              type: string
              enum: [pending, completed]
    responses:
      200:
        description: Tarea actualizada
        schema:
          type: object
      404:
        description: Task not found
    """
    data = request.get_json() or {}
    db = get_db()
    
    # Check if task exists
    cur = db.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
    if not cur:
        return jsonify({"error": "Task not found"}), 404
    
    db.execute("""
        UPDATE tasks 
        SET title=?, description=?, status=?, updated_at=CURRENT_TIMESTAMP 
        WHERE id=?
    """, (
        data.get("title", cur["title"]),
        data.get("description", cur["description"]),
        data.get("status", cur["status"]),
        task_id
    ))
    db.commit()
    
    row = db.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
    return jsonify(dict(row))

# DELETE task
@app.route("/api/tasks/<int:task_id>", methods=["DELETE"])
def delete_task(task_id):
    """
    Eliminar una tarea
    ---
    tags:
      - Tasks
    parameters:
      - in: path
        name: task_id
        type: integer
        required: true
        description: ID de la tarea
    responses:
      200:
        description: Tarea eliminada correctamente
        schema:
          type: object
          properties:
            ok:
              type: boolean
            message:
              type: string
    """
    db = get_db()
    db.execute("DELETE FROM tasks WHERE id=?", (task_id,))
    db.commit()
    return jsonify({"ok": True, "message": "Task deleted"})

########## FRONTEND SIMPLE ##########
INDEX_HTML = """
<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Mini Task Manager</title>
<link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/css/bootstrap.min.css" rel="stylesheet">
<style>
    body { padding: 20px; background-color: #f5f5f5; }
    .task-card { margin-bottom: 10px; }
    .completed { opacity: 0.6; text-decoration: line-through; }
</style>
</head>
<body>
<div class="container">
    <h1 class="mb-4">📝 Mini Task Manager</h1>
    
    <!-- Add Task Form -->
    <div class="card mb-4">
        <div class="card-body">
            <h5 class="card-title">Nueva Tarea</h5>
            <div class="row g-2">
                <div class="col-md-6">
                    <input type="text" id="taskTitle" class="form-control" placeholder="Título de la tarea">
                </div>
                <div class="col-md-4">
                    <input type="text" id="taskDesc" class="form-control" placeholder="Descripción (opcional)">
                </div>
                <div class="col-md-2">
                    <button class="btn btn-primary w-100" onclick="addTask()">Agregar</button>
                </div>
            </div>
        </div>
    </div>
    
    <!-- Tasks List -->
    <div id="tasksList"></div>
</div>

<script>
async function loadTasks() {
    const response = await fetch('/api/tasks');
    const tasks = await response.json();
    
    let html = '<h4 class="mb-3">Tareas (' + tasks.length + ')</h4>';
    
    if (tasks.length === 0) {
        html += '<div class="alert alert-info">No hay tareas. ¡Agrega una!</div>';
    } else {
        tasks.forEach(task => {
            const statusClass = task.status === 'completed' ? 'completed' : '';
            html += `
            <div class="card task-card">
                <div class="card-body ${statusClass}">
                    <div class="d-flex justify-content-between">
                        <div>
                            <h5 class="card-title">${task.title}</h5>
                            ${task.description ? `<p class="card-text">${task.description}</p>` : ''}
                            <small class="text-muted">Creada: ${new Date(task.created_at).toLocaleString()}</small>
                        </div>
                        <div class="btn-group">
                            <button class="btn btn-sm ${task.status === 'completed' ? 'btn-secondary' : 'btn-success'}" 
                                    onclick="toggleTask(${task.id}, '${task.status}')">
                                ${task.status === 'completed' ? 'Pendiente' : 'Completar'}
                            </button>
                            <button class="btn btn-sm btn-danger" onclick="deleteTask(${task.id})">Eliminar</button>
                        </div>
                    </div>
                </div>
            </div>`;
        });
    }
    
    document.getElementById('tasksList').innerHTML = html;
}

async function addTask() {
    const title = document.getElementById('taskTitle').value;
    const description = document.getElementById('taskDesc').value;
    
    if (!title) {
        alert('El título es requerido');
        return;
    }
    
    const response = await fetch('/api/tasks', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ title, description })
    });
    
    if (response.ok) {
        document.getElementById('taskTitle').value = '';
        document.getElementById('taskDesc').value = '';
        loadTasks();
    }
}

async function toggleTask(id, currentStatus) {
    const newStatus = currentStatus === 'completed' ? 'pending' : 'completed';
    
    await fetch(`/api/tasks/${id}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ status: newStatus })
    });
    
    loadTasks();
}

async function deleteTask(id) {
    if (confirm('¿Eliminar esta tarea?')) {
        await fetch(`/api/tasks/${id}`, { method: 'DELETE' });
        loadTasks();
    }
}

// Load tasks on page load
loadTasks();
</script>
</body>
</html>
"""

@app.route("/")
def index():
    return render_template_string(INDEX_HTML)

########## App start ##########
if __name__ == "__main__":
    # Remove existing DB for clean start
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    
    with app.app_context():
        init_db()
        
        # Add some sample tasks
        db = get_db()
        sample_tasks = [
            ("Instalar Python 3.x", "Descargar e instalar Python desde python.org", "completed"),
            ("Instalar Flask", "Ejecutar: pip install flask", "completed"),
            ("Probar la aplicación", "Ejecutar python app_simple.py y abrir navegador", "pending")
        ]
        
        for title, desc, status in sample_tasks:
            db.execute(
                "INSERT INTO tasks (title, description, status) VALUES (?, ?, ?)",
                (title, desc, status)
            )
        db.commit()
    
    print("=" * 50)
    print("MINI TASK MANAGER - Instalación y prueba")
    print("=" * 50)
    print("\n✅ Base de datos inicializada con tareas de ejemplo")
    print("🌐 Servidor web iniciado en: http://127.0.0.1:8080")
    print("🌐 openAPI iniciado en: http://127.0.0.1:8080/apidocs")
    print("\n📋 TAREAS DE EJEMPLO CREADAS:")
    print("   1. Instalar Python 3.x [COMPLETADA]")
    print("   2. Instalar Flask [COMPLETADA]")
    print("   3. Probar la aplicación [PENDIENTE]")
    print("\n⚠️  Para detener el servidor: Presiona Ctrl+C")
    print("=" * 50)
    
    app.run(host="127.0.0.1", port=8080, debug=True)