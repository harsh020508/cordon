import { useEffect, useMemo, useRef, useState } from 'react'
import {
  Captions,
  Pause,
  Play,
  RotateCcw,
  Volume2,
  VolumeX,
} from 'lucide-react'
import type { DeepfakeUiStrings } from './i18n'

export interface VttCue {
  start: number
  end: number
  text: string
}

function parseTimestamp(raw: string): number {
  const cleaned = raw.trim().replace(',', '.')
  const parts = cleaned.split(':')
  if (parts.length === 3) {
    return Number(parts[0]) * 3600 + Number(parts[1]) * 60 + Number(parts[2])
  }
  if (parts.length === 2) {
    return Number(parts[0]) * 60 + Number(parts[1])
  }
  return 0
}

export function parseVtt(raw: string): VttCue[] {
  const blocks = raw.replace(/\r/g, '').split(/\n\n+/)
  const cues: VttCue[] = []
  for (const block of blocks) {
    const lines = block.trim().split('\n')
    if (!lines.length || lines[0].startsWith('WEBVTT') || lines[0].startsWith('NOTE')) continue
    const timeIdx = lines.findIndex((l) => l.includes('-->'))
    if (timeIdx === -1) continue
    const [startRaw, endRaw] = lines[timeIdx].split('-->')
    const start = parseTimestamp(startRaw)
    const end = parseTimestamp((endRaw || '').trim().split(/\s+/)[0])
    const text = lines.slice(timeIdx + 1).join(' ').replace(/<[^>]+>/g, '').trim()
    if (text && !Number.isNaN(start) && !Number.isNaN(end)) {
      cues.push({ start, end, text })
    }
  }
  return cues
}

function formatTime(sec: number): string {
  if (!Number.isFinite(sec) || sec < 0) return '0:00'
  const m = Math.floor(sec / 60)
  const s = Math.floor(sec % 60)
  return `${m}:${String(s).padStart(2, '0')}`
}

function useSubtitleCues(subtitleUrl: string | null | undefined) {
  const [cues, setCues] = useState<VttCue[]>([])
  useEffect(() => {
    let active = true
    if (!subtitleUrl) {
      setCues([])
      return
    }
    fetch(subtitleUrl)
      .then((res) => (res.ok ? res.text() : ''))
      .then((txt) => {
        if (active) setCues(txt ? parseVtt(txt) : [])
      })
      .catch(() => {
        if (active) setCues([])
      })
    return () => {
      active = false
    }
  }, [subtitleUrl])
  return cues
}

export function DeepfakeAudioPlayer({
  audioUrl,
  subtitleUrl,
  speakerName,
  speakerRole,
  organization,
  themeColor = '#c6ff00',
  script,
  strings,
}: {
  audioUrl: string | null | undefined
  subtitleUrl?: string | null
  speakerName: string
  speakerRole: string
  organization: string
  themeColor?: string
  script: string
  strings: DeepfakeUiStrings
}) {
  const audioRef = useRef<HTMLAudioElement>(null)
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const audioCtxRef = useRef<AudioContext | null>(null)
  const analyserRef = useRef<AnalyserNode | null>(null)
  const sourceRef = useRef<MediaElementAudioSourceNode | null>(null)
  const rafRef = useRef<number | null>(null)

  const cues = useSubtitleCues(subtitleUrl)

  const [playing, setPlaying] = useState(false)
  const [currentTime, setCurrentTime] = useState(0)
  const [duration, setDuration] = useState(0)
  const [muted, setMuted] = useState(false)
  const [volume, setVolume] = useState(0.95)
  const [rate, setRate] = useState(1)
  const [showCaptions, setShowCaptions] = useState(true)
  const [mediaError, setMediaError] = useState(false)

  useEffect(() => {
    setPlaying(false)
    setCurrentTime(0)
    setMediaError(false)
    if (audioRef.current) {
      audioRef.current.pause()
      audioRef.current.currentTime = 0
      audioRef.current.playbackRate = rate
      audioRef.current.load()
    }
  }, [audioUrl])

  // Deterministic bar profile so each speaker's idle waveform looks distinct.
  const seedBars = useMemo(() => {
    let h = 2166136261
    const key = `${speakerName}:${audioUrl ?? ''}`
    for (let i = 0; i < key.length; i++) {
      h ^= key.charCodeAt(i)
      h = Math.imul(h, 16777619)
    }
    const arr: number[] = []
    for (let i = 0; i < 64; i++) {
      h ^= h << 13
      h ^= h >>> 17
      h ^= h << 5
      arr.push(0.18 + (Math.abs(h) % 74) / 100)
    }
    return arr
  }, [speakerName, audioUrl])

  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return
    const ctx = canvas.getContext('2d')
    if (!ctx) return

    const drawStatic = () => {
      const w = canvas.width
      const h = canvas.height
      ctx.clearRect(0, 0, w, h)
      const count = seedBars.length
      const step = w / count
      const progress = duration > 0 ? currentTime / duration : 0
      for (let i = 0; i < count; i++) {
        const amp = seedBars[i]
        const barH = Math.max(6, amp * (h - 14))
        const x = i * step + 1.5
        const y = (h - barH) / 2
        const played = i / count <= progress
        ctx.fillStyle = played ? themeColor : 'rgba(184, 184, 184, 0.28)'
        ctx.fillRect(x, y, Math.max(2, step - 3), barH)
      }
    }

    if (!playing || !analyserRef.current) {
      drawStatic()
      return
    }

    const analyser = analyserRef.current
    const buffer = new Uint8Array(analyser.frequencyBinCount)

    const render = () => {
      const w = canvas.width
      const h = canvas.height
      analyser.getByteFrequencyData(buffer)
      ctx.clearRect(0, 0, w, h)
      const count = 64
      const step = w / count
      for (let i = 0; i < count; i++) {
        const idx = Math.floor((i / count) * (buffer.length * 0.65))
        const norm = Math.max(0.12, (buffer[idx] || 0) / 255)
        const barH = Math.max(6, norm * (h - 10))
        const x = i * step + 1.5
        const y = (h - barH) / 2
        ctx.fillStyle = themeColor
        ctx.globalAlpha = 0.45 + norm * 0.55
        ctx.fillRect(x, y, Math.max(2, step - 3), barH)
      }
      ctx.globalAlpha = 1
      rafRef.current = requestAnimationFrame(render)
    }

    rafRef.current = requestAnimationFrame(render)
    return () => {
      if (rafRef.current) cancelAnimationFrame(rafRef.current)
    }
  }, [playing, currentTime, duration, seedBars, themeColor])

  function ensureAudioGraph() {
    const el = audioRef.current
    if (!el || audioCtxRef.current) return
    try {
      const Ctx = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext
      if (!Ctx) return
      const ctx = new Ctx()
      const analyser = ctx.createAnalyser()
      analyser.fftSize = 256
      const source = ctx.createMediaElementSource(el)
      source.connect(analyser)
      analyser.connect(ctx.destination)
      audioCtxRef.current = ctx
      analyserRef.current = analyser
      sourceRef.current = source
    } catch {
      // Fallback safely to static progress waveform
    }
  }

  const activeCue = useMemo(
    () => cues.find((c) => currentTime >= c.start && currentTime <= c.end + 0.15) ?? null,
    [cues, currentTime]
  )

  function togglePlay() {
    const el = audioRef.current
    if (!el) return
    ensureAudioGraph()
    if (audioCtxRef.current?.state === 'suspended') {
      void audioCtxRef.current.resume().catch(() => {})
    }
    if (el.paused) {
      void el.play().catch(() => {
        setPlaying(false)
        setMediaError(true)
      })
    } else {
      el.pause()
    }
  }

  function replay() {
    const el = audioRef.current
    if (!el) return
    ensureAudioGraph()
    el.currentTime = 0
    setMediaError(false)
    void el.play().catch(() => {
      setPlaying(false)
      setMediaError(true)
    })
  }

  function seek(t: number) {
    const el = audioRef.current
    if (!el) return
    el.currentTime = t
    setCurrentTime(t)
  }

  function changeVolume(v: number) {
    const el = audioRef.current
    setVolume(v)
    setMuted(v === 0)
    if (el) {
      el.volume = v
      el.muted = v === 0
    }
  }

  function toggleMute() {
    const el = audioRef.current
    const next = !muted
    setMuted(next)
    if (el) el.muted = next
  }

  function cycleRate() {
    const next = rate === 1 ? 1.25 : rate === 1.25 ? 0.75 : 1
    setRate(next)
    if (audioRef.current) audioRef.current.playbackRate = next
  }

  if (!audioUrl) {
    return (
      <div className="rounded-control border border-line bg-rail p-6 text-center text-xs text-muted">
        {strings.noMediaNote}
      </div>
    )
  }

  return (
    <div className="overflow-hidden rounded-control border border-line bg-rail">
      <audio
        ref={audioRef}
        src={audioUrl}
        preload="metadata"
        crossOrigin="anonymous"
        onPlay={() => setPlaying(true)}
        onPause={() => setPlaying(false)}
        onEnded={() => setPlaying(false)}
        onError={() => setMediaError(true)}
        onTimeUpdate={(e) => setCurrentTime(e.currentTarget.currentTime)}
        onLoadedMetadata={(e) => setDuration(e.currentTarget.duration || 0)}
      />

      <div className="border-b border-line bg-surface px-5 py-4">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <p className="font-mono text-[11px] text-muted">{strings.speakerLabel}</p>
            <p className="mt-0.5 text-[15px] font-medium text-ink">{speakerName}</p>
            <p className="text-xs text-secondary">{speakerRole} · {organization}</p>
          </div>
          <span className="rounded-[2px] border border-warn-line bg-warn-soft px-2 py-1 font-mono text-[11px] text-warn-ink">
            {strings.syntheticBadge}
          </span>
        </div>

        <div className="mt-4 rounded-control border border-line bg-rail p-3">
          <canvas
            ref={canvasRef}
            width={640}
            height={78}
            onClick={(e) => {
              if (!duration) return
              const rect = e.currentTarget.getBoundingClientRect()
              const ratio = Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width))
              seek(ratio * duration)
            }}
            className="h-[68px] w-full cursor-pointer"
            aria-label="Audio waveform visualization"
          />
        </div>

        {mediaError && (
          <p className="mt-2.5 text-xs text-negative-ink">{strings.playbackError}</p>
        )}

        <div className="mt-3 flex items-center gap-3">
          <input
            type="range"
            min={0}
            max={Math.max(duration, 0.1)}
            step={0.05}
            value={Math.min(currentTime, duration || 0)}
            onChange={(e) => seek(Number(e.target.value))}
            aria-label="Seek audio"
            className="h-1.5 flex-1 cursor-pointer accent-[var(--accent)]"
          />
          <span className="w-[82px] text-right font-mono text-[11px] tabular text-muted">
            {formatTime(currentTime)} / {formatTime(duration)}
          </span>
        </div>

        <div className="mt-3 flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-1.5">
            <button type="button" onClick={togglePlay} className="btn btn-primary btn-sm px-3" aria-label={playing ? 'Pause' : 'Play'}>
              {playing ? <Pause size={14} aria-hidden="true" /> : <Play size={14} aria-hidden="true" />}
              <span>{playing ? 'Pause' : 'Play'}</span>
            </button>
            <button type="button" onClick={replay} className="btn btn-ghost btn-sm px-2" title={strings.replay} aria-label={strings.replay}>
              <RotateCcw size={14} aria-hidden="true" />
            </button>
            <button type="button" onClick={toggleMute} className="btn btn-ghost btn-sm px-2" aria-label={muted ? 'Unmute' : 'Mute'}>
              {muted || volume === 0 ? <VolumeX size={14} aria-hidden="true" /> : <Volume2 size={14} aria-hidden="true" />}
            </button>
            <input
              type="range"
              min={0}
              max={1}
              step={0.05}
              value={muted ? 0 : volume}
              onChange={(e) => changeVolume(Number(e.target.value))}
              aria-label="Volume"
              className="h-1 w-20 cursor-pointer accent-[var(--accent)]"
            />
          </div>

          <div className="flex items-center gap-1.5">
            <button type="button" onClick={cycleRate} className="btn btn-ghost btn-sm font-mono text-[11px]" aria-label="Playback speed">
              {rate}×
            </button>
            <button
              type="button"
              onClick={() => setShowCaptions((v) => !v)}
              className={`btn btn-sm text-[11px] ${showCaptions ? 'btn-secondary border-accent-line text-accent-ink' : 'btn-ghost'}`}
            >
              <Captions size={13} aria-hidden="true" />
              <span>{showCaptions ? strings.subtitlesOn : strings.subtitlesOff}</span>
            </button>
          </div>
        </div>
      </div>

      {showCaptions && (
        <div className="px-5 py-3.5 text-[13px] leading-relaxed text-secondary">
          {cues.length > 0 ? (
            <ul className="space-y-1.5">
              {cues.map((cue, idx) => {
                const isActive = activeCue === cue
                return (
                  <li key={idx}>
                    <button
                      type="button"
                      onClick={() => seek(cue.start)}
                      className={`flex w-full items-start gap-2.5 rounded-[2px] px-2 py-1 text-left transition-colors ${
                        isActive ? 'border-l-2 border-accent bg-accent-soft text-ink' : 'hover:bg-row-hover'
                      }`}
                    >
                      <span className="mt-0.5 font-mono text-[11px] tabular text-muted">{formatTime(cue.start)}</span>
                      <span>{cue.text}</span>
                    </button>
                  </li>
                )
              })}
            </ul>
          ) : (
            <p>{script}</p>
          )}
        </div>
      )}
    </div>
  )
}
