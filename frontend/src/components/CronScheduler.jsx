import { useState, useEffect } from 'react'
import { Clock, Play, Pause, Trash2, Plus, RotateCcw } from 'lucide-react'

export function CronScheduler() {
  const [jobs, setJobs] = useState([])
  const [showCreate, setShowCreate] = useState(false)
  const [newJob, setNewJob] = useState({
    name: '',
    schedule: '30m',
    prompt: ''
  })

  useEffect(() => {
    loadJobs()
  }, [])

  async function loadJobs() {
    // Real impl: fetch('/api/v1/cron?action=list')
    setJobs([
      {
        job_id: 'abc123',
        name: 'Daily Summary',
        schedule: '0 9 * * *',
        enabled: true,
        next_run: '2026-06-13T09:00:00',
        last_run: '2026-06-12T09:00:00',
        success_count: 15,
        failure_count: 0
      },
      {
        job_id: 'def456',
        name: 'Health Check',
        schedule: '5m',
        enabled: true,
        next_run: '2026-06-12T06:40:00',
        last_run: '2026-06-12T06:35:00',
        success_count: 287,
        failure_count: 2
      }
    ])
  }

  async function createJob() {
    // Real impl: POST /api/v1/cron?action=create
    console.log('Creating job:', newJob)
    setShowCreate(false)
    setNewJob({ name: '', schedule: '30m', prompt: '' })
    loadJobs()
  }

  async function toggleJob(jobId, enabled) {
    // Real impl: POST /api/v1/cron?action=pause/resume
    console.log(`Job ${jobId} ${enabled ? 'resumed' : 'paused'}`)
    loadJobs()
  }

  async function removeJob(jobId) {
    // Real impl: POST /api/v1/cron?action=remove
    console.log('Removing job:', jobId)
    loadJobs()
  }

  async function runNow(jobId) {
    // Real impl: POST /api/v1/cron?action=run
    console.log('Running job:', jobId)
  }

  return (
    <div className="flex flex-col h-full">
      {/* Header */}
      <div className="p-4 border-b border-border flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Clock className="w-5 h-5 text-primary" />
          <h3 className="font-semibold">Cron Scheduler</h3>
        </div>
        
        <button
          onClick={() => setShowCreate(!showCreate)}
          className="flex items-center gap-2 px-3 py-2 bg-primary text-primary-foreground rounded-lg hover:opacity-90 transition-opacity text-sm"
        >
          <Plus className="w-4 h-4" />
          New Job
        </button>
      </div>

      {/* Create Form */}
      {showCreate && (
        <div className="p-4 border-b border-border bg-accent/50">
          <div className="space-y-3">
            <input
              type="text"
              placeholder="Job name"
              value={newJob.name}
              onChange={(e) => setNewJob({...newJob, name: e.target.value})}
              className="w-full px-3 py-2 bg-input border border-border rounded-lg text-foreground focus:outline-none focus:border-ring"
            />
            
            <select
              value={newJob.schedule}
              onChange={(e) => setNewJob({...newJob, schedule: e.target.value})}
              className="w-full px-3 py-2 bg-input border border-border rounded-lg text-foreground focus:outline-none focus:border-ring"
            >
              <option value="5m">Every 5 minutes</option>
              <option value="30m">Every 30 minutes</option>
              <option value="1h">Every hour</option>
              <option value="0 9 * * *">Daily at 9am</option>
              <option value="0 0 * * 0">Weekly on Sunday</option>
            </select>
            
            <textarea
              placeholder="Prompt to execute..."
              value={newJob.prompt}
              onChange={(e) => setNewJob({...newJob, prompt: e.target.value})}
              rows={3}
              className="w-full px-3 py-2 bg-input border border-border rounded-lg text-foreground focus:outline-none focus:border-ring resize-none"
            />
            
            <div className="flex gap-2">
              <button
                onClick={createJob}
                className="flex-1 px-3 py-2 bg-primary text-primary-foreground rounded-lg hover:opacity-90 transition-opacity"
              >
                Create Job
              </button>
              <button
                onClick={() => setShowCreate(false)}
                className="px-3 py-2 bg-accent rounded-lg hover:opacity-80 transition-opacity"
              >
                Cancel
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Jobs List */}
      <div className="flex-1 overflow-y-auto">
        {jobs.map(job => (
          <div
            key={job.job_id}
            className="p-4 border-b border-border hover:bg-accent/50 transition-colors"
          >
            <div className="flex items-start justify-between mb-2">
              <div>
                <div className="font-medium">{job.name}</div>
                <div className="text-xs text-secondary mt-1">
                  Schedule: <code className="px-2 py-0.5 bg-accent rounded">{job.schedule}</code>
                </div>
              </div>
              
              <div className={`px-2 py-1 rounded-full text-xs font-medium ${
                job.enabled 
                  ? 'bg-green-500/20 text-green-500' 
                  : 'bg-gray-500/20 text-gray-500'
              }`}>
                {job.enabled ? 'Active' : 'Paused'}
              </div>
            </div>
            
            <div className="text-xs text-secondary flex items-center gap-4 mb-3">
              <span>Next: {new Date(job.next_run).toLocaleString()}</span>
              <span>✓ {job.success_count}</span>
              <span className="text-orange-500">✗ {job.failure_count}</span>
            </div>
            
            <div className="flex gap-2">
              <button
                onClick={() => toggleJob(job.job_id, !job.enabled)}
                className="flex items-center gap-1 px-2 py-1 bg-accent rounded hover:opacity-80 transition-opacity text-xs"
              >
                {job.enabled ? (
                  <>
                    <Pause className="w-3 h-3" />
                    Pause
                  </>
                ) : (
                  <>
                    <RotateCcw className="w-3 h-3" />
                    Resume
                  </>
                )}
              </button>
              
              <button
                onClick={() => runNow(job.job_id)}
                className="flex items-center gap-1 px-2 py-1 bg-primary text-primary-foreground rounded hover:opacity-90 transition-opacity text-xs"
              >
                <Play className="w-3 h-3" />
                Run Now
              </button>
              
              <button
                onClick={() => removeJob(job.job_id)}
                className="flex items-center gap-1 px-2 py-1 bg-red-500/20 text-red-500 rounded hover:bg-red-500/30 transition-colors text-xs"
              >
                <Trash2 className="w-3 h-3" />
                Delete
              </button>
            </div>
          </div>
        ))}
        
        {jobs.length === 0 && (
          <div className="flex flex-col items-center justify-center h-40 text-secondary">
            <Clock className="w-12 h-12 mb-2 opacity-20" />
            <div className="text-sm">No scheduled jobs</div>
          </div>
        )}
      </div>
    </div>
  )
}