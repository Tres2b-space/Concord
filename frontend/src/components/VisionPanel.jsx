import { useState } from 'react'
import { Eye, Upload, Image as ImageIcon, Loader2 } from 'lucide-react'

export function VisionPanel() {
  const [image, setImage] = useState(null)
  const [question, setQuestion] = useState('What is in this image?')
  const [analyzing, setAnalyzing] = useState(false)
  const [result, setResult] = useState(null)

  async function handleImageUpload(e) {
    const file = e.target.files[0]
    if (!file) return

    // Convert to data URL for preview
    const reader = new FileReader()
    reader.onload = (e) => {
      setImage(e.target.result)
    }
    reader.readAsDataURL(file)
  }

  async function analyzeImage() {
    if (!image) return
    
    setAnalyzing(true)
    setResult(null)
    
    try {
      // In real impl: POST to backend
      // const formData = new FormData()
      // formData.append('image', image)
      // formData.append('question', question)
      // const res = await fetch('/api/v1/tools/vision', {
      //   method: 'POST',
      //   body: formData
      // })
      // const data = await res.json()
      
      // Simulate analysis
      await new Promise(r => setTimeout(r, 2000))
      
      setResult({
        description: "This is a simulated vision analysis. In production, this would analyze the actual image using NVIDIA's vision API (meta/llama-3.2-90b-vision-instruct).",
        objects: ["Simulated Object 1", "Simulated Object 2"],
        text: "No text detected (simulation)",
        answer: question === "What is in this image?" 
          ? "The image appears to show [analysis would appear here in production]. The system uses base64 encoding to send images to the vision model."
          : "Answer would appear here..."
      })
    } catch (err) {
      setResult({ error: err.message })
    } finally {
      setAnalyzing(false)
    }
  }

  return (
    <div className="flex flex-col h-full">
      {/* Header */}
      <div className="p-4 border-b border-border flex items-center gap-2">
        <Eye className="w-5 h-5 text-primary" />
        <h3 className="font-semibold">Concord Vision</h3>
      </div>

      {/* Upload Area */}
      <div className="p-4 border-b border-border">
        <label className="flex flex-col items-center justify-center w-full h-32 border-2 border-dashed border-border rounded-lg cursor-pointer hover:bg-accent/50 transition-colors">
          <div className="flex flex-col items-center justify-center pt-5 pb-6">
            {image ? (
              <img src={image} alt="Preview" className="max-h-24 rounded" />
            ) : (
              <>
                <Upload className="w-8 h-8 mb-2 text-secondary" />
                <p className="text-sm text-secondary">
                  <span className="font-semibold">Click to upload</span> or drag and drop
                </p>
                <p className="text-xs text-secondary">PNG, JPG, GIF (MAX 10MB)</p>
              </>
            )}
          </div>
          <input
            type="file"
            className="hidden"
            accept="image/*"
            onChange={handleImageUpload}
          />
        </label>
      </div>

      {/* Question Input */}
      <div className="p-4 border-b border-border">
        <input
          type="text"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="Ask about this image..."
          className="w-full px-3 py-2 bg-input border border-border rounded-lg text-foreground text-sm focus:outline-none focus:border-ring"
        />
      </div>

      {/* Analyze Button */}
      <div className="p-3 border-b border-border">
        <button
          onClick={analyzeImage}
          disabled={!image || analyzing}
          className="w-full flex items-center justify-center gap-2 px-4 py-2 bg-primary text-primary-foreground rounded-lg hover:opacity-90 transition-opacity disabled:opacity-50 disabled:cursor-not-allowed"
        >
          {analyzing ? (
            <>
              <Loader2 className="w-4 h-4 animate-spin" />
              Analyzing...
            </>
          ) : (
            <>
              <ImageIcon className="w-4 h-4" />
              Analyze Image
            </>
          )}
        </button>
      </div>

      {/* Results */}
      <div className="flex-1 overflow-y-auto p-4">
        {!result && !analyzing && (
          <div className="flex flex-col items-center justify-center h-full text-secondary">
            <Eye className="w-12 h-12 mb-2 opacity-20" />
            <p className="text-sm">Upload an image to analyze</p>
          </div>
        )}

        {analyzing && !result && (
          <div className="flex flex-col items-center justify-center h-full text-secondary">
            <Loader2 className="w-8 h-8 animate-spin mb-2" />
            <p className="text-sm">Analyzing with vision model...</p>
          </div>
        )}

        {result && (
          <div className="space-y-4">
            {result.error ? (
              <div className="p-3 bg-red-500/20 border border-red-500/50 rounded-lg text-red-500 text-sm">
                Error: {result.error}
              </div>
            ) : (
              <>
                <div>
                  <h4 className="font-semibold mb-2 text-sm">Description</h4>
                  <p className="text-sm text-secondary">{result.description}</p>
                </div>

                {result.answer && result.answer !== result.description && (
                  <div>
                    <h4 className="font-semibold mb-2 text-sm">Answer</h4>
                    <p className="text-sm text-secondary">{result.answer}</p>
                  </div>
                )}

                {result.objects && result.objects.length > 0 && (
                  <div>
                    <h4 className="font-semibold mb-2 text-sm">Detected Objects</h4>
                    <div className="flex flex-wrap gap-2">
                      {result.objects.map((obj, i) => (
                        <span
                          key={i}
                          className="px-2 py-1 bg-accent rounded-full text-xs"
                        >
                          {obj}
                        </span>
                      ))}
                    </div>
                  </div>
                )}

                {result.text && (
                  <div>
                    <h4 className="font-semibold mb-2 text-sm">Extracted Text</h4>
                    <p className="text-sm text-secondary font-mono">{result.text}</p>
                  </div>
                )}
              </>
            )}
          </div>
        )}
      </div>

      {/* Footer */}
      <div className="p-2 border-t border-border bg-card/50">
        <div className="text-xs text-secondary flex items-center justify-between">
          <span>Powered by NVIDIA Vision API</span>
          <span>meta/llama-3.2-90b-vision</span>
        </div>
      </div>
    </div>
  )
}