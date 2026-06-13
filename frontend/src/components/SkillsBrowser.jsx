import { useState, useEffect } from 'react'
import { BookOpen, FileCode, FolderOpen, Clock, Users, Hammer } from 'lucide-react'

const categoryIcons = {
  development: FileCode,
  devops: Hammer,
  'data-science': BookOpen,
  general: FolderOpen
}

export function SkillsBrowser() {
  const [skills, setSkills] = useState([])
  const [selectedSkill, setSelectedSkill] = useState(null)
  const [loading, setLoading] = useState(true)
  const [filter, setFilter] = useState('all')

  useEffect(() => {
    loadSkills()
  }, [])

  async function loadSkills() {
    try {
      // Real impl: fetch('/api/v1/skills')
      // Placeholder data
      setSkills([
        {
          name: 'github-pr-workflow',
          description: 'Create and manage GitHub PRs',
          category: 'development',
          steps: 5
        },
        {
          name: 'python-debugging',
          description: 'Debug Python applications with pdb',
          category: 'development',
          steps: 7
        },
        {
          name: 'data-pipeline',
          description: 'Build ETL pipelines',
          category: 'data-science',
          steps: 6
        },
        {
          name: 'docker-deploy',
          description: 'Deploy with Docker',
          category: 'devops',
          steps: 8
        }
      ])
    } catch (err) {
      console.error('Failed to load skills', err)
    } finally {
      setLoading(false)
    }
  }

  async function loadSkill(name) {
    // Real impl: fetch(`/api/v1/skills/${name}`)
    setSelectedSkill({
      name,
      description: 'Skill loaded...',
      steps: ['Step 1...', 'Step 2...', 'Step 3...'],
      pitfalls: ['Watch out for X', 'Don\'t forget Y'],
      triggers: ['Create PR', 'Submit code']
    })
  }

  const categories = ['all', ...new Set(skills.map(s => s.category))]

  const filtered = filter === 'all' 
    ? skills 
    : skills.filter(s => s.category === filter)

  return (
    <div className="flex h-full">
      {/* Skills List */}
      <div className="w-80 border-r border-border flex flex-col">
        <div className="p-4 border-b border-border">
          <div className="flex items-center gap-2 mb-3">
            <BookOpen className="w-5 h-5 text-primary" />
            <h3 className="font-semibold">Concord Skills</h3>
          </div>
          
          {/* Category Filter */}
          <div className="flex gap-1 overflow-x-auto">
            {categories.map(cat => (
              <button
                key={cat}
                onClick={() => setFilter(cat)}
                className={`px-3 py-1 text-xs rounded-full whitespace-nowrap transition-colors ${
                  filter === cat
                    ? 'bg-primary text-primary-foreground'
                    : 'bg-accent text-secondary hover:text-foreground'
                }`}
              >
                {cat}
              </button>
            ))}
          </div>
        </div>

        <div className="flex-1 overflow-y-auto">
          {loading ? (
            <div className="p-4 text-secondary text-sm">Loading skills...</div>
          ) : (
            filtered.map(skill => {
              const Icon = categoryIcons[skill.category] || FolderOpen
              
              return (
                <button
                  key={skill.name}
                  onClick={() => loadSkill(skill.name)}
                  className={`w-full p-4 text-left border-b border-border hover:bg-accent transition-colors ${
                    selectedSkill?.name === skill.name ? 'bg-accent' : ''
                  }`}
                >
                  <div className="flex items-start gap-3">
                    <Icon className="w-5 h-5 text-primary mt-0.5" />
                    <div className="flex-1 min-w-0">
                      <div className="font-medium text-sm truncate">
                        {skill.name}
                      </div>
                      <div className="text-xs text-secondary mt-1">
                        {skill.description}
                      </div>
                      <div className="text-xs text-secondary mt-2 flex items-center gap-2">
                        <span className="flex items-center gap-1">
                          <Clock className="w-3 h-3" />
                          {skill.steps} steps
                        </span>
                      </div>
                    </div>
                  </div>
                </button>
              )
            })
          )}
        </div>
      </div>

      {/* Skill Detail */}
      <div className="flex-1 overflow-y-auto">
        {selectedSkill ? (
          <div className="p-6">
            <div className="mb-6">
              <h2 className="text-2xl font-bold mb-2">{selectedSkill.name}</h2>
              <p className="text-secondary">{selectedSkill.description}</p>
            </div>

            {selectedSkill.triggers && (
              <div className="mb-6">
                <h3 className="font-semibold mb-2 flex items-center gap-2">
                  <Users className="w-4 h-4" />
                  Triggers
                </h3>
                <div className="flex flex-wrap gap-2">
                  {selectedSkill.triggers.map((trigger, i) => (
                    <span key={i} className="px-3 py-1 bg-accent rounded-full text-xs">
                      {trigger}
                    </span>
                  ))}
                </div>
              </div>
            )}

            <div className="mb-6">
              <h3 className="font-semibold mb-3">Steps</h3>
              <ol className="space-y-2">
                {selectedSkill.steps?.map((step, i) => (
                  <li key={i} className="flex gap-3">
                    <span className="flex-shrink-0 w-6 h-6 bg-primary text-primary-foreground rounded-full flex items-center justify-center text-xs font-bold">
                      {i + 1}
                    </span>
                    <span className="pt-0.5">{step}</span>
                  </li>
                ))}
              </ol>
            </div>

            {selectedSkill.pitfalls && (
              <div>
                <h3 className="font-semibold mb-3 flex items-center gap-2">
                  <Hammer className="w-4 h-4" />
                  Pitfalls
                </h3>
                <ul className="space-y-2">
                  {selectedSkill.pitfalls.map((pitfall, i) => (
                    <li key={i} className="flex gap-2 text-secondary">
                      <span className="text-orange-500">⚠️</span>
                      <span>{pitfall}</span>
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        ) : (
          <div className="flex items-center justify-center h-full text-secondary">
            Select a skill to view details
          </div>
        )}
      </div>
    </div>
  )
}