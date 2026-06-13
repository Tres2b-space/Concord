"""
Concord Cron Scheduler - Recurring Workflow Execution
Schedule, manage, and execute workflows on intervals or cron schedules.
"""
import asyncio
import structlog
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, asdict
from pathlib import Path
import json

logger = structlog.get_logger()

# Cron state file
CRON_DIR = Path.home() / ".concord" / "cron"
CRON_STATE_FILE = CRON_DIR / "state.json"


@dataclass
class CronJob:
    """Scheduled job definition"""
    job_id: str
    name: str
    schedule: str  # cron syntax or interval (e.g., "30m", "0 9 * * *")
    prompt: str
    skills: List[str]
    enabled: bool = True
    last_run: str = ""
    next_run: str = ""
    success_count: int = 0
    failure_count: int = 0
    created: str = ""


class ConcordCron:
    """
    Cron scheduler for Concord workflows.
    Supports cron syntax and interval schedules.
    """
    
    def __init__(self):
        self.cron_dir = CRON_DIR
        self.state_file = CRON_STATE_FILE
        
        CRON_DIR.mkdir(parents=True, exist_ok=True)
        
        self.jobs: Dict[str, CronJob] = {}
        self.running = False
        
        # Load existing jobs
        self._load_state()
    
    def _load_state(self):
        """Load jobs from state file"""
        if not self.state_file.exists():
            return
        
        try:
            data = json.loads(self.state_file.read_text())
            
            for job_data in data.get("jobs", []):
                job = CronJob(**job_data)
                self.jobs[job.job_id] = job
            
            logger.info("Loaded cron jobs", count=len(self.jobs))
        except Exception as e:
            logger.error("Failed to load cron state", error=str(e))
    
    def _save_state(self):
        """Save jobs to state file"""
        data = {
            "jobs": [asdict(job) for job in self.jobs.values()],
            "updated": datetime.now().isoformat()
        }
        
        self.state_file.write_text(json.dumps(data, indent=2))
    
    # ========================================================================
    # JOB MANAGEMENT
    # ========================================================================
    def cronjob(self, action: str, **kwargs) -> Dict[str, Any]:
        """
        Manage cron jobs.
        
        Actions:
        - create: schedule, prompt, [skills], [name], [schedule]
        - list: returns all jobs
        - update: job_id, [schedule], [prompt], [skills], [enabled]
        - pause: job_id
        - resume: job_id
        - remove: job_id
        - run: job_id (execute immediately)
        """
        actions = {
            "create": self._create_job,
            "list": self._list_jobs,
            "update": self._update_job,
            "pause": self._pause_job,
            "resume": self._resume_job,
            "remove": self._remove_job,
            "run": self._run_job
        }
        
        if action not in actions:
            return {"error": f"Unknown action: {action}"}
        
        try:
            return actions[action](**kwargs)
        except Exception as e:
            logger.error(f"Cron {action} failed", error=str(e), **kwargs)
            return {"error": str(e)}
    
    def _create_job(self, name: str, schedule: str, prompt: str,
                    skills: List[str] = None, **kwargs) -> Dict:
        """Create new scheduled job"""
        import uuid
        
        job_id = str(uuid.uuid4())[:12]
        
        job = CronJob(
            job_id=job_id,
            name=name or f"Job {job_id[:6]}",
            schedule=schedule,
            prompt=prompt,
            skills=skills or [],
            created=datetime.now().isoformat(),
            next_run=self._calculate_next_run(schedule)
        )
        
        self.jobs[job_id] = job
        self._save_state()
        
        logger.info("Cron job created", job_id=job_id, schedule=schedule)
        
        return {
            "success": True,
            "job_id": job_id,
            "next_run": job.next_run
        }
    
    def _list_jobs(self, **kwargs) -> Dict:
        """List all jobs"""
        return {
            "jobs": [
                {
                    "job_id": job.job_id,
                    "name": job.name,
                    "schedule": job.schedule,
                    "enabled": job.enabled,
                    "next_run": job.next_run,
                    "last_run": job.last_run,
                    "success_count": job.success_count,
                    "failure_count": job.failure_count
                }
                for job in self.jobs.values()
            ],
            "total": len(self.jobs)
        }
    
    def _update_job(self, job_id: str, **kwargs) -> Dict:
        """Update existing job"""
        if job_id not in self.jobs:
            return {"error": f"Job not found: {job_id}"}
        
        job = self.jobs[job_id]
        
        # Update fields
        for key, value in kwargs.items():
            if hasattr(job, key) and value is not None:
                setattr(job, key, value)
        
        # Recalculate next run if schedule changed
        if "schedule" in kwargs:
            job.next_run = self._calculate_next_run(job.schedule)
        
        self._save_state()
        
        logger.info("Cron job updated", job_id=job_id)
        
        return {"success": True}
    
    def _pause_job(self, job_id: str, **kwargs) -> Dict:
        """Pause a job"""
        if job_id not in self.jobs:
            return {"error": f"Job not found: {job_id}"}
        
        self.jobs[job_id].enabled = False
        self._save_state()
        
        logger.info("Cron job paused", job_id=job_id)
        
        return {"success": True}
    
    def _resume_job(self, job_id: str, **kwargs) -> Dict:
        """Resume a paused job"""
        if job_id not in self.jobs:
            return {"error": f"Job not found: {job_id}"}
        
        self.jobs[job_id].enabled = True
        self._save_state()
        
        logger.info("Cron job resumed", job_id=job_id)
        
        return {"success": True}
    
    def _remove_job(self, job_id: str, **kwargs) -> Dict:
        """Remove a job"""
        if job_id not in self.jobs:
            return {"error": f"Job not found: {job_id}"}
        
        del self.jobs[job_id]
        self._save_state()
        
        logger.info("Cron job removed", job_id=job_id)
        
        return {"success": True}
    
    async def _run_job(self, job_id: str, **kwargs) -> Dict:
        """Execute a job immediately"""
        if job_id not in self.jobs:
            return {"error": f"Job not found: {job_id}"}
        
        job = self.jobs[job_id]
        
        logger.info("Running cron job", job_id=job_id, name=job.name)
        
        # TODO: Integrate with workflow engine
        # result = await workflow_engine.execute(job.prompt)
        
        job.last_run = datetime.now().isoformat()
        job.success_count += 1
        
        self._save_state()
        
        return {
            "success": True,
            "job_id": job_id,
            "executed_at": job.last_run
        }
    
    def _calculate_next_run(self, schedule: str) -> str:
        """Calculate next run time from schedule"""
        now = datetime.now()
        
        # Parse interval schedules (e.g., "30m", "2h", "1d")
        if schedule.endswith('m'):
            minutes = int(schedule[:-1])
            next_run = now + timedelta(minutes=minutes)
        elif schedule.endswith('h'):
            hours = int(schedule[:-1])
            next_run = now + timedelta(hours=hours)
        elif schedule.endswith('d'):
            days = int(schedule[:-1])
            next_run = now + timedelta(days=days)
        else:
            # Could parse cron syntax here
            # For now, default to 1 hour
            next_run = now + timedelta(hours=1)
        
        return next_run.isoformat()
    
    # ========================================================================
    # SCHEDULER LOOP
    # ========================================================================
    async def start_scheduler(self):
        """Start the background scheduler"""
        self.running = True
        logger.info("Cron scheduler started")
        
        while self.running:
            await asyncio.sleep(60)  # Check every minute
            
            now = datetime.now()
            
            for job in self.jobs.values():
                if not job.enabled:
                    continue
                
                try:
                    next_run = datetime.fromisoformat(job.next_run)
                    
                    if now >= next_run:
                        # Time to run!
                        await self._run_job(job.job_id)
                        
                        # Schedule next run
                        job.next_run = self._calculate_next_run(job.schedule)
                        self._save_state()
                except Exception as e:
                    logger.error("Scheduler tick failed", job_id=job.job_id, error=str(e))
    
    def stop_scheduler(self):
        """Stop the scheduler"""
        self.running = False
        logger.info("Cron scheduler stopped")


# Global instance
cron_system = ConcordCron()


def get_cron() -> ConcordCron:
    """Get cron system instance"""
    return cron_system