from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import sqlite3

app = FastAPI()

DB_NAME = "tasks.db"

def get_connection(db_name):
    # Creates sql database connection
    conn = sqlite3.connect(db_name)

    # Creates a cursor for executing SQL 
    cursor = conn.cursor()

    # Returns connection and cursor to be used
    return conn, cursor

def create_table():
    conn, cursor = get_connection(DB_NAME)

    query = """
    CREATE TABLE IF NOT EXISTS tasks (
        id INTEGER PRIMARY KEY,
        description TEXT NOT NULL,
        completed BOOLEAN NOT NULL DEFAULT FALSE
    )
    """

    try:
        with conn:
            cursor.execute(query)
    
    except sqlite3.Error as e:
        raise

create_table()

class Task(BaseModel):
    description: str
    completed: bool = False

class TaskResponse(Task):
    id: int

class TaskUpdate(BaseModel):
    description: str | None = None
    completed: bool | None = None

@app.get("/")
def root():
    return {"message": "Welcome to the Task Manager API"}

@app.post("/tasks")
def create_task(task: Task, status_code=201):
    conn, cursor = get_connection(DB_NAME)
    try:
        with conn:
            cursor.execute(
                "INSERT INTO tasks (description, completed) VALUES (?, ?)",
                (task.description, task.completed)
            )

        return {
            "id": cursor.lastrowid,
            "description": task.description,
            "completed": task.completed,
        }
    except sqlite3.Error as e:
        print(e)
        raise HTTPException(
            status_code = 500,
            detail = "Failed to create task"
        )

    finally:
        conn.close


@app.get("/tasks")
def get_tasks(response_model=TaskResponse):
    conn, cursor = get_connection(DB_NAME)
    try:
        with conn:
            results = cursor.execute("SELECT * FROM tasks").fetchall()

            tasks = []

            for row in results:
                tasks.append({
                    "id": row[0],
                    "description": row[1],
                    "completed": bool(row[2])
                })
            
            return tasks
    except sqlite3.Error as e:
        print(e)
        raise HTTPException(
            status_code = 500,
            detail = "Failed to retrieve tasks"
        )
    
    finally:
        conn.close()

@app.get("/tasks/{task_id}", response_model=TaskResponse)
def get_task(task_id:int):
    conn, cursor = get_connection(DB_NAME)

    try:
        with conn:
            task = cursor.execute(
                "SELECT * FROM tasks WHERE id = ?", 
                (task_id,)
            ).fetchone()

            if task is None:
                raise HTTPException(
                    status_code=404,
                    detail="Task not found"
                )
            return {
                "id": task[0],
                "description": task[1],
                "completed": bool(task[2])
            }
    except sqlite3.Error as e:
        print(e)
        raise HTTPException(
            status_code = 500,
            detail = "Failed to retrieve task"
        )
    finally:
        conn.close()

@app.delete("/tasks/{task_id}")
def delete_task(task_id:int, status_code=204):
    conn, cursor = get_connection(DB_NAME)

    try:
        with conn:
            task = cursor.execute(
                "DELETE FROM tasks WHERE id = ?", 
                (task_id,)
            ).fetchone()
            return 
    except sqlite3.Error as e:
        print(e)
        raise HTTPException(
            status_code = 500,
            detail = "Failed to retrieve task"
        )
    finally:
        conn.close()

        
@app.patch("/tasks/{task_id}", response_model=TaskResponse)
def update_task(task_id:int, updates: TaskUpdate):
    conn, cursor = get_connection(DB_NAME)

    try:
        with conn:
            current_task = cursor.execute(
                "SELECT * FROM tasks WHERE id = ?",
                (task_id,)
            ).fetchone()

            if current_task is None:
                raise HTTPException(
                    status_code=404,
                    detail="Task not found"
                )
            update_data = updates.model_dump(exclude_unset=True)

            set_clause = ", ".join(f"{column} = ?" for column in update_data)

            values = list(update_data.values())
            values.append(task_id)

            cursor.execute(
                f"UPDATE tasks SET {set_clause} WHERE id = ?",
                values
            )

            updated_task = cursor.execute(
                "SELECT * FROM tasks WHERE id = ?",
                (task_id,)
            ).fetchone()

            return {
                "id": updated_task[0],
                "description": updated_task[1],
                "completed":updated_task[2]
            }
    except sqlite3.Error as e:
        print(e)
        raise HTTPException(
            status_code = 500,
            detail = "Failed to retrieve task"
        )
    finally:
        conn.close()