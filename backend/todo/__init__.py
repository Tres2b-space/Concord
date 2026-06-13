"""
Concord Todo Manager - Task Tracking Within Workflows
Create, update, and manage todo lists with priority ordering.
"""
import structlog
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict
from datetime import datetime
import uuid

logger = structlog.get_logger()


@dataclass
class TodoItem:
    id: str
    content: str
    status: str  # pending, in_progress, completed, cancelled
    priority: int = 0
    created: str = ""
    updated: str = ""


class ConcordTodo:
    """
    Todo management for Concord workflows.
    Supports priority ordering, auto-completion, and merge updates.
    """
    
    def __init__(self):
        self.todos: Dict[str, TodoItem] = {}
        self.current_in_progress: Optional[str] = None
    
    def __call__(self, todos: List[Dict] = None, merge: bool = False) -> Dict:
        """
        Main entry point - create/update or read todos.
        
        Args:
            todos: Array of todo items to write (omit to read)
            merge: If True, update existing by id. If False, replace entire list.
            
        Returns:
            Current full todo list
        """
        if todos is None:
            # Read mode
            return self._read_todos()
        else:
            # Write mode
            return self._write_todos(todos, merge)
    
    def _read_todos(self) -> Dict:
        """Read current todo list"""
        items = [asdict(item) for item in self.todos.values()]
        
        # Sort by priority (descending) then created
        items.sort(key=lambda x: (-x['priority'], x['created']))
        
        return {
            "todos": items,
            "summary": {
                "total": len(items),
                "pending": sum(1 for t in items if t['status'] == 'pending'),
                "in_progress": sum(1 for t in items if t['status'] == 'in_progress'),
                "completed": sum(1 for t in items if t['status'] == 'completed'),
                "cancelled": sum(1 for t in items if t['status'] == 'cancelled')
            }
        }
    
    def _write_todos(self, todos: List[Dict], merge: bool) -> Dict:
        """Write todos"""
        if not merge:
            # Replace entire list
            self.todos.clear()
            self.current_in_progress = None
        
        now = datetime.now().isoformat()
        
        for item in todos:
            todo_id = item.get('id', str(uuid.uuid4())[:12])
            
            if todo_id in self.todos and merge:
                # Update existing
                existing = self.todos[todo_id]
                
                if 'content' in item:
                    existing.content = item['content']
                if 'status' in item:
                    existing.status = item['status']
                    
                    # Enforce: only one in_progress at a time
                    if item['status'] == 'in_progress':
                        if self.current_in_progress and self.current_in_progress != todo_id:
                            # Mark previous as pending
                            self.todos[self.current_in_progress].status = 'pending'
                        self.current_in_progress = todo_id
                    elif item['status'] in ['completed', 'cancelled']:
                        if self.current_in_progress == todo_id:
                            self.current_in_progress = None
                
                if 'priority' in item:
                    existing.priority = item['priority']
                
                existing.updated = now
            else:
                # Create new
                self.todos[todo_id] = TodoItem(
                    id=todo_id,
                    content=item.get('content', ''),
                    status=item.get('status', 'pending'),
                    priority=item.get('priority', 0),
                    created=now,
                    updated=now
                )
                
                if item.get('status') == 'in_progress':
                    self.current_in_progress = todo_id
        
        return self._read_todos()
    
    def add_todo(self, content: str, priority: int = 0) -> str:
        """Add single todo, returns ID"""
        todos = self._read_todos()['todos']
        todos.append({
            'id': str(uuid.uuid4())[:12],
            'content': content,
            'status': 'pending',
            'priority': priority
        })
        
        result = self._write_todos(todos, merge=True)
        return result['todos'][-1]['id']
    
    def complete_todo(self, todo_id: str) -> Dict:
        """Mark todo as completed"""
        if todo_id not in self.todos:
            return {"error": f"Todo not found: {todo_id}"}
        
        self.todos[todo_id].status = 'completed'
        self.todos[todo_id].updated = datetime.now().isoformat()
        
        if self.current_in_progress == todo_id:
            self.current_in_progress = None
        
        return self._read_todos()
    
    def cancel_todo(self, todo_id: str) -> Dict:
        """Cancel a todo"""
        if todo_id not in self.todos:
            return {"error": f"Todo not found: {todo_id}"}
        
        self.todos[todo_id].status = 'cancelled'
        self.todos[todo_id].updated = datetime.now().isoformat()
        
        if self.current_in_progress == todo_id:
            self.current_in_progress = None
        
        return self._read_todos()
    
    def start_todo(self, todo_id: str) -> Dict:
        """Mark todo as in_progress (automatically pauses others)"""
        if todo_id not in self.todos:
            return {"error": f"Todo not found: {todo_id}"}
        
        # Pause current in_progress if exists
        if self.current_in_progress:
            self.todos[self.current_in_progress].status = 'pending'
            self.todos[self.current_in_progress].updated = datetime.now().isoformat()
        
        self.todos[todo_id].status = 'in_progress'
        self.todos[todo_id].updated = datetime.now().isoformat()
        self.current_in_progress = todo_id
        
        return self._read_todos()
    
    def get_pending_todos(self) -> List[Dict]:
        """Get all pending todos"""
        return [
            asdict(t) for t in self.todos.values()
            if t.status == 'pending'
        ]
    
    def get_active_todo(self) -> Optional[Dict]:
        """Get currently active (in_progress) todo"""
        if not self.current_in_progress:
            return None
        return asdict(self.todos[self.current_in_progress])
    
    def clear_completed(self) -> Dict:
        """Remove all completed/cancelled todos"""
        to_remove = [
            tid for tid, todo in self.todos.items()
            if todo.status in ['completed', 'cancelled']
        ]
        
        for tid in to_remove:
            del self.todos[tid]
        
        logger.info("Cleared completed todos", count=len(to_remove))
        
        return self._read_todos()


# Global instance
todo_system = ConcordTodo()


def get_todo() -> ConcordTodo:
    """Get todo system instance"""
    return todo_system