import { useState } from 'react'
import { Volume2, Play, Pause, Download, List } from 'lucide-react'

export function TTSPanel() {
  const [text, setText] = useState('')
  const [voice, setVoice] = useState('default')
  const [synthesizing, setSynthesizing] = useState(false)
  const [playing, setPlaying] = useState(false)
  const [audioUrl, setAudioUrl] = useState(null)
  const [duration, setDuration] = useState(0)

  const voices = [
    { id: 'default', name: 'Default (USA)' },
    { id: 'narrator', name: 'Narrator' },
    { id: 'professional', name: 'Professional' },
    { id: 'friendly', name: 'Friendly' },
    { id: 'energetic', name: 'Energetic' }
  ]

  async function synthesize() {
    if (!text.trim()) return
    
    setSynthesizing(true)
    setAudioUrl(null)
    
    try {
      // Real impl: POST /api/v1/tts
      // const res = await fetch('/api/v1/tts/synthesize', {
      //   method: 'POST',
      //   body: JSON.stringify({ text, voice })
      // })
      // const data = await res.json()
      // setAudioUrl(data.audio_path)
      
      // Simulation
      await new Promise(r => setTimeout(r, 1500))
      console.log('Synthesizing with voice:', voice)
      setDuration(3000) // 3 seconds simulated
    } catch (err) {
      console.error('TTS failed:', err)
    } finally {
      setSynthesizing(false)
    }
  }

  function playAudio() {
    // In real impl: create Audio object and play
    setPlaying(true)
    setTimeout(() => setPlaying(false), duration)
  }

  return (
    <div className="flex flex-col h-full">
      {/* Header */}
      <div className="p-4 border-b border-border flex items-center gap-2">
        <Volume2 className="w-5 h-5 text-primary" />
        <h3 className="font-semibold">Text-to-Speech</h3>
      </div>

      {/* Voice Selection */}
      <div className="p-4 border-b border-border">
        <label className="text-sm text-secondary mb-2 block">Voice</label>
        <select
          value={voice}
          onChange={(e) => setVoice(e.target.value)}
          className="w-full px-3 py-2 bg-input border border-border rounded-lg text-foreground text-sm focus:outline-none focus:border-ring"
        >
          {voices.map(v => (
            <option key={v.id} value={v.id}>{v.name}</option>
          ))}
        </select>
      </div>

      {/* Text Input */}
      <div className="p-4 border-b border-border flex-1 flex flex-col">
        <label className="text-sm text-secondary mb-2 block">Text to Synthesize</label>
        <textarea
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="Enter text to convert to speech..."
          rows={6}
          className="w-full px-3 py-2 bg-input border border-border rounded-lg text-foreground text-sm focus:outline-none focus:border-ring resize-none"
        />
        <div className="text-xs text-secondary mt-1 text-right">
          {text.length} characters
        </div>
      </div>

      {/* Controls */}
      <div className="p-3 border-b border-border flex gap-2">
        <button
          onClick={synthesize}
          disabled={!text.trim() || synthesizing}
          className="flex-1 flex items-center justify-center gap-2 px-4 py-2 bg-primary text-primary-foreground rounded-lg hover:opacity-90 transition-opacity disabled:opacity-50 disabled:cursor-not-allowed"
        >
          {synthesizing ? (
            <>
              <span className="animate-pulse">⚡</span>
              Synthesizing...
            </>
          ) : (
            <>
              <Volume2 className="w-4 h-4" />
              Synthesize
            </>
          )}
        </button>
        
        {audioUrl && (
          <button
            onClick={playAudio}
            disabled={playing}
            className="px-4 py-2 bg-accent rounded-lg hover:opacity-80 transition-opacity"
          >
            {playing ? <Pause className="w-4 h-4" /> : <Play className="w-4 h-4" />}
          </button>
        )}
      </div>

      {/* Output */}
      <div className="flex-1 overflow-y-auto p-4">
        {!audioUrl && !synthesizing && (
          <div className="flex flex-col items-center justify-center h-full text-secondary">
            <Volume2 className="w-12 h-12 mb-2 opacity-20" />
            <p className="text-sm">Enter text and synthesize</p>
          </div>
        )}
        
        {synthesizing && (
          <div className="flex flex-col items-center justify-center h-full text-secondary">
            <div className="animate-pulse text-2xl mb-2">🔊</div>
            <p className="text-sm">Generating speech...</p>
          </div>
        )}
        
        {audioUrl && (
          <div className="space-y-4">
            <div className="p-3 bg-accent rounded-lg">
              <div className="flex items-center gap-2 mb-2">
                <Play className="w-4 h-4 text-primary" />
                <span className="font-medium">Speech Generated</span>
              </div>
              <div className="text-sm text-secondary">
                Duration: {(duration / 1000).toFixed(1)}s
                <br />
                Voice: {voices.find(v => v.id === voice)?.name}
              </div>
            </div>
            
            <div className="flex gap-2">
              <button className="flex-1 flex items-center justify-center gap-2 px-3 py-2 bg-accent rounded-lg hover:opacity-80 transition-opacity text-sm">
                <Play className="w-4 h-4" />
                Play
              </button>
              <button className="flex items-center gap-2 px-3 py-2 bg-accent rounded-lg hover:opacity-80 transition-opacity text-sm">
                <Download className="w-4 h-4" />
                Download
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Footer */}
      <div className="p-2 border-t border-border bg-card/50">
        <div className="text-xs text-secondary">
          Voice synthesis via API
        </div>
      </div>
    </div>
  )
}