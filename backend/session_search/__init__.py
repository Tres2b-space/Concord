"""
Concord Session Search - Conversation History & Search
SQLite + FTS5 for full-text search across past sessions.
Supports scroll pagination, FTS5 queries, session browser.
"""
import sqlite3
from pathlib import Path
from typing import Dict, List, Optional, Any
import json
import structlog
from datetime import datetime

logger = structlog.get_logger()


class ConcordSessionSearch:
    """
    Session search system for Concord.
    Full-text search across conversation history with FTS5.
    """
    
    def __init__(self, db_path: Optional[str] = None):
        if db_path:
            self.db_path = Path(db_path)
        else:
            self.db_path = Path.home() / ".concord" / "sessions.db"
        
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()
    
    def _init_db(self):
        """Initialize SQLite database with FTS5"""
        with sqlite3.connect(self.db_path) as conn:
            # Enable FTS5
            conn.execute("PRAGMA journal_mode=WAL")
            
            # Create sessions table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS sessions (
                    session_id TEXT PRIMARY KEY,
                    title TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    model TEXT,
                    provider TEXT
                )
            """)
            
            # Create messages table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT,
                    role TEXT,
                    content TEXT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (session_id) REFERENCES sessions(session_id)
                )
            """)
            
            # Create FTS5 virtual table for full-text search
            conn.execute("""
                CREATE VIRTUAL TABLE IF NOT EXISTS messages_fts USING fts5(
                    content,
                    content='messages',
                    content_rowid='id'
                )
            """)
            
            # Create triggers for FTS5 auto-sync
            conn.execute("""
                CREATE TRIGGER IF NOT EXISTS messages_ai AFTER INSERT ON messages BEGIN
                    INSERT INTO messages_fts(rowid, content) VALUES (new.id, new.content);
                END
            """)
            
            conn.execute("""
                CREATE TRIGGER IF NOT EXISTS messages_ad AFTER DELETE ON messages BEGIN
                    INSERT INTO messages_fts(messages_fts, rowid, content) 
                    VALUES('delete', old.id, old.content);
                END
            """)
            
            conn.execute("""
                CREATE TRIGGER IF NOT EXISTS messages_au AFTER UPDATE ON messages BEGIN
                    INSERT INTO messages_fts(messages_fts, rowid, content) 
                    VALUES('delete', old.id, old.content);
                    INSERT INTO messages_fts(rowid, content) VALUES (new.id, new.content);
                END
            """)
            
            # Create index for session lookups
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_messages_session 
                ON messages(session_id)
            """)
            
            conn.commit()
        
        logger.info("Session search initialized", db_path=str(self.db_path))
    
    def add_session(self, session_id: str, title: str, model: str = None, provider: str = None):
        """Add a new session"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT OR REPLACE INTO sessions (session_id, title, model, provider, updated_at)
                VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
            """, (session_id, title, model, provider))
            conn.commit()
        
        logger.info("Session added", session_id=session_id, title=title)
    
    def add_message(self, session_id: str, role: str, content: str):
        """Add a message to a session"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO messages (session_id, role, content)
                VALUES (?, ?, ?)
            """, (session_id, role, content))
            
            # Update session timestamp
            conn.execute("""
                UPDATE sessions SET updated_at = CURRENT_TIMESTAMP
                WHERE session_id = ?
            """, (session_id,))
            
            conn.commit()
        
        logger.debug("Message added", session_id=session_id, role=role)
    
    def search(
        self,
        query: str,
        limit: int = 10,
        offset: int = 0,
        session_id: Optional[str] = None
    ) -> Dict:
        """
        Search messages using FTS5.
        
        Args:
            query: FTS5 query (supports AND, OR, phrases, wildcards)
            limit: Max results
            offset: For pagination
            session_id: Optional filter to specific session
            
        Returns:
            {
                "total": int,
                "limit": int,
                "offset": int,
                "results": [
                    {
                        "session_id": str,
                        "message_id": int,
                        "role": str,
                        "content": str,
                        "timestamp": str,
                        "snippet": str  # Highlighted snippet
                    }
                ]
            }
        """
        logger.info("Searching sessions", query=query, limit=limit)
        
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            
            # Build query with optional session filter
            if session_id:
                sql = """
                    SELECT m.session_id, m.id as message_id, m.role, m.content, 
                           m.timestamp, 
                           snippets(messages_fts, 0, '[', ']', '...', 5) as snippet
                    FROM messages m
                    JOIN messages_fts ON m.id = messages_fts.rowid
                    WHERE messages_fts MATCH ?
                    AND m.session_id = ?
                    ORDER BY m.timestamp DESC
                    LIMIT ? OFFSET ?
                """
                params = (query, session_id, limit, offset)
            else:
                sql = """
                    SELECT m.session_id, m.id as message_id, m.role, m.content,
                           m.timestamp,
                           snippets(messages_fts, 0, '[', ']', '...', 5) as snippet
                    FROM messages m
                    JOIN messages_fts ON m.id = messages_fts.rowid
                    WHERE messages_fts MATCH ?
                    ORDER BY m.timestamp DESC
                    LIMIT ? OFFSET ?
                """
                params = (query, limit, offset)
            
            results = conn.execute(sql, params).fetchall()
            
            # Get total count
            count_sql = "SELECT COUNT(*) FROM messages_fts WHERE messages_fts MATCH ?"
            count_params = (query,)
            
            if session_id:
                count_sql = """
                    SELECT COUNT(*) FROM messages m
                    JOIN messages_fts ON m.id = messages_fts.rowid
                    WHERE messages_fts MATCH ? AND m.session_id = ?
                """
                count_params = (query, session_id)
            
            total = conn.execute(count_sql, count_params).fetchone()[0]
            
            return {
                "total": total,
                "limit": limit,
                "offset": offset,
                "results": [dict(row) for row in results]
            }
    
    def get_session(self, session_id: str, limit: int = 50, offset: int = 0) -> Dict:
        """
        Get messages from a specific session (scroll mode).
        
        Args:
            session_id: Session to retrieve
            limit: Messages per page
            offset: For pagination
            
        Returns:
            {
                "session_id": str,
                "title": str,
                "total_messages": int,
                "messages": [
                    {"id": int, "role": str, "content": str, "timestamp": str}
                ]
            }
        """
        logger.info("Getting session", session_id=session_id)
        
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            
            # Get session info
            session = conn.execute("""
                SELECT * FROM sessions WHERE session_id = ?
            """, (session_id,)).fetchone()
            
            if not session:
                return {"error": "Session not found", "session_id": session_id}
            
            # Get messages
            messages = conn.execute("""
                SELECT id, role, content, timestamp
                FROM messages
                WHERE session_id = ?
                ORDER BY timestamp ASC
                LIMIT ? OFFSET ?
            """, (session_id, limit, offset)).fetchall()
            
            # Get total count
            total = conn.execute("""
                SELECT COUNT(*) FROM messages WHERE session_id = ?
            """, (session_id,)).fetchone()[0]
            
            return {
                "session_id": session_id,
                "title": session["title"],
                "created_at": session["created_at"],
                "total_messages": total,
                "messages": [dict(msg) for msg in messages]
            }
    
    def get_recent_sessions(self, limit: int = 20) -> List[Dict]:
        """Get recent sessions chronologically"""
        logger.info("Getting recent sessions", limit=limit)
        
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            
            sessions = conn.execute("""
                SELECT * FROM sessions
                ORDER BY updated_at DESC
                LIMIT ?
            """, (limit,)).fetchall()
            
            return [dict(s) for s in sessions]
    
    def delete_session(self, session_id: str):
        """Delete a session and all its messages"""
        logger.info("Deleting session", session_id=session_id)
        
        with sqlite3.connect(self.db_path) as conn:
            # Delete messages first (FK cascade might handle this)
            conn.execute("DELETE FROM messages WHERE session_id = ?", (session_id,))
            conn.execute("DELETE FROM sessions WHERE session_id = ?", (session_id,))
            conn.commit()
    
    def search_wildcard(self, prefix: str, limit: int = 10) -> Dict:
        """
        Search with wildcard (prefix matching).
        E.g., search_wildcard("deploy*") finds deploy, deployment, deploying
        
        Args:
            prefix: Prefix with optional * wildcard
            limit: Max results
            
        Returns:
            Search results dict
        """
        # FTS5 supports prefix queries with * wildcard
        query = prefix if prefix.endswith("*") else f"{prefix}*"
        return self.search(query, limit=limit)


# Global instance
session_search = ConcordSessionSearch()


def get_session_search(db_path: Optional[str] = None) -> ConcordSessionSearch:
    """Get session search instance"""
    if db_path:
        return ConcordSessionSearch(db_path)
    return session_search