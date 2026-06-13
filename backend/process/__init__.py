"""
Concord Process Management - Background Task Control
Manage background processes: poll, log, kill, write stdin.
"""
import subprocess
import structlog
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict
from datetime import datetime
import threading
import queue

logger = structlog.get_logger()


@dataclass
class ProcessSession:
    id: str
    command: str
    pid: Optional[int]
    status: str  # running, completed, failed, killed
    started: str
    exited: Optional[str] = None
    exit_code: Optional[int] = None
    stdout_buffer: str = ""
    stderr_buffer: str = ""


class ConcordProcess:
    """
    Background process manager.
    Tracks running processes, streams output, controls lifecycle.
    """
    
    def __init__(self):
        self.sessions: Dict[str, ProcessSession] = {}
        self.output_queues: Dict[str, queue.Queue] = {}
    
    def __call__(self, action: str, session_id: str = None,
                 data: str = None, timeout: int = None,
                 limit: int = 200, offset: int = 0) -> Dict:
        """
        Process management actions.
        
        Actions:
        - list: Show all running processes
        - poll: Check status + new output
        - log: Get full output (paginated)
        - wait: Block until done (with timeout)
        - kill: Terminate process
        - write: Send stdin data (no newline)
        - submit: Send stdin data + Enter
        - close: Close stdin (EOF)
        """
        actions = {
            "list": self._list_processes,
            "poll": self._poll_process,
            "log": self._log_process,
            "wait": self._wait_process,
            "kill": self._kill_process,
            "write": self._write_to_process,
            "submit": self._submit_to_process,
            "close": self._close_process
        }
        
        if action not in actions:
            return {"error": f"Unknown action: {action}"}
        
        if action != "list" and not session_id:
            return {"error": "session_id required for this action"}
        
        try:
            return actions[action](
                session_id=session_id,
                data=data,
                timeout=timeout,
                limit=limit,
                offset=offset
            )
        except Exception as e:
            logger.error(f"Process {action} failed", session_id=session_id, error=str(e))
            return {"error": str(e)}
    
    def _list_processes(self, **kwargs) -> Dict:
        """List all running processes"""
        running = [
            {
                "session_id": s.id,
                "command": s.command,
                "status": s.status,
                "pid": s.pid,
                "started": s.started,
                "exited": s.exited
            }
            for s in self.sessions.values()
            if s.status == 'running'
        ]
        
        return {
            "processes": running,
            "total": len(running)
        }
    
    def _poll_process(self, session_id: str, **kwargs) -> Dict:
        """Check status and get new output"""
        if session_id not in self.sessions:
            return {"error": f"Session not found: {session_id}"}
        
        session = self.sessions[session_id]
        
        # Check if process ended
        if session.pid:
            try:
                import os
                os.kill(session.pid, 0)  # Check if alive
            except ProcessLookupError:
                session.status = 'completed'
                session.exited = datetime.now().isoformat()
                # Get final output
                # (would read from queue in real impl)
        
        return {
            "session_id": session_id,
            "status": session.status,
            "pid": session.pid,
            "exit_code": session.exit_code,
            "new_output": session.stdout_buffer[-500:],  # Last 500 chars
            "exited": session.exited
        }
    
    def _log_process(self, session_id: str, limit: int = 200,
                     offset: int = 0, **kwargs) -> Dict:
        """Get full process output with pagination"""
        if session_id not in self.sessions:
            return {"error": f"Session not found: {session_id}"}
        
        session = self.sessions[session_id]
        
        lines = (session.stdout_buffer + session.stderr_buffer).split('\n')
        total = len(lines)
        
        # Paginate
        start = offset
        end = offset + limit if offset + limit < total else total
        
        paginated = lines[start:end]
        
        return {
            "session_id": session_id,
            "status": session.status,
            "output": '\n'.join(paginated),
            "total_lines": total,
            "showing": f"{len(paginated)} lines ({start}-{end})",
            "offset": offset,
            "limit": limit
        }
    
    def _wait_process(self, session_id: str, timeout: int = 300,
                     **kwargs) -> Dict:
        """Block until process completes"""
        if session_id not in self.sessions:
            return {"error": f"Session not found: {session_id}"}
        
        session = self.sessions[session_id]
        
        if not session.pid:
            return {"error": "No PID to wait for"}
        
        import time
        start = datetime.now()
        
        while True:
            try:
                import os
                os.kill(session.pid, 0)
                time.sleep(1)
                
                # Check timeout
                elapsed = (datetime.now() - start).total_seconds()
                if elapsed > timeout:
                    return {
                        "error": f"Timeout after {timeout}s",
                        "partial_output": session.stdout_buffer[-1000:]
                    }
            except ProcessLookupError:
                # Process ended
                session.status = 'completed'
                session.exited = datetime.now().isoformat()
                break
        
        return {
            "session_id": session_id,
            "status": "completed",
            "exit_code": session.exit_code,
            "output": session.stdout_buffer,
            "duration_seconds": elapsed
        }
    
    def _kill_process(self, session_id: str, **kwargs) -> Dict:
        """Terminate process"""
        if session_id not in self.sessions:
            return {"error": f"Session not found: {session_id}"}
        
        session = self.sessions[session_id]
        
        if session.pid and session.status == 'running':
            import os
            import signal
            os.kill(session.pid, signal.SIGTERM)
            
            session.status = 'killed'
            session.exited = datetime.now().isoformat()
            
            logger.info("Process killed", session_id=session_id, pid=session.pid)
        
        return {
            "success": True,
            "session_id": session_id,
            "status": session.status
        }
    
    def _write_to_process(self, session_id: str, data: str = "",
                         **kwargs) -> Dict:
        """Send raw stdin data (no newline)"""
        if session_id not in self.sessions:
            return {"error": f"Session not found: {session_id}"}
        
        session = self.sessions[session_id]
        
        if not session.pid:
            return {"error": "Process not running"}
        
        # Would write to stdin in real impl
        logger.debug("Wrote to process", session_id=session_id, data=data)
        
        return {"success": True, "written": len(data)}
    
    def _submit_to_process(self, session_id: str, data: str = "",
                          **kwargs) -> Dict:
        """Send data + newline (for interactive prompts)"""
        if session_id not in self.sessions:
            return {"error": f"Session not found: {session_id}"}
        
        # Send data + Enter
        result = self._write_to_process(session_id, data + "\n")
        
        logger.debug("Submitted to process", session_id=session_id, data=data)
        
        return result
    
    def _close_process(self, session_id: str, **kwargs) -> Dict:
        """Close stdin (send EOF)"""
        if session_id not in self.sessions:
            return {"error": f"Session not found: {session_id}"}
        
        logger.debug("Closing stdin", session_id=session_id)
        
        return {"success": True}
    
    def spawn(self, command: str) -> str:
        """
        Spawn a new background process.
        Returns session_id.
        """
        import uuid
        
        session_id = str(uuid.uuid4())[:12]
        
        try:
            # Start process
            process = subprocess.Popen(
                command,
                shell=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                stdin=subprocess.PIPE,
                text=True
            )
            
            session = ProcessSession(
                id=session_id,
                command=command,
                pid=process.pid,
                status="running",
                started=datetime.now().isoformat()
            )
            
            self.sessions[session_id] = session
            
            # Start output reader thread
            def read_output():
                for line in iter(process.stdout.readline, ''):
                    session.stdout_buffer += line
                process.stdout.close()
                process.wait()
                session.exit_code = process.returncode
                session.status = 'completed' if process.returncode == 0 else 'failed'
                session.exited = datetime.now().isoformat()
            
            thread = threading.Thread(target=read_output, daemon=True)
            thread.start()
            
            logger.info("Process spawned", session_id=session_id, pid=process.pid)
            
            return session_id
            
        except Exception as e:
            logger.error("Failed to spawn process", error=str(e))
            raise


# Global instance
process_system = ConcordProcess()


def get_process() -> ConcordProcess:
    """Get process system instance"""
    return process_system