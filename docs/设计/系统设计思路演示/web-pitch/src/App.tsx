/**
 * 路演入口 · 一步一屏
 * 业务：系统设计思路 Web 演示；上游：main；下游：StepChrome / StepViews
 */
import { DeckBackdrop } from './components/effects/DeckBackdrop'
import { FlowParticles } from './components/effects/FlowParticles'
import { StepChrome } from './components/pitch/StepChrome'
import { renderStep } from './components/pitch/StepViews'
import { PITCH_STEPS } from './content/pitchSteps'
import { usePitchStore } from './store/pitchStore'
import './App.css'

function App() {
  const index = usePitchStore((s) => s.index)
  const step = PITCH_STEPS[index]

  return (
    <div className="app-root">
      <DeckBackdrop />
      <FlowParticles />
      <StepChrome>{renderStep(step.id)}</StepChrome>
    </div>
  )
}

export default App
