import { useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import { useQuery, useMutation } from '@tanstack/react-query'
import toast from 'react-hot-toast'
import { projectsApi, scenesApi, exportApi } from '../services/api'
import { Scene, Shot } from '../types'
import {
  ArrowLeftIcon,
  PlayIcon,
  ArrowDownTrayIcon,
  SpeakerWaveIcon,
} from '@heroicons/react/24/outline'

export default function Timeline() {
  const { projectId } = useParams<{ projectId: string }>()
  const [playing, setPlaying] = useState(false)

  const { data: project } = useQuery({
    queryKey: ['project', projectId],
    queryFn: () => projectsApi.get(projectId!).then((res) => res.data),
    enabled: !!projectId,
  })

  const { data: scenes } = useQuery({
    queryKey: ['scenes', projectId],
    queryFn: () => scenesApi.list(projectId!).then((res) => res.data),
    enabled: !!projectId,
  })

  const { data: timelineInfo } = useQuery({
    queryKey: ['timeline', projectId],
    queryFn: () => exportApi.getTimeline(projectId!).then((res) => res.data),
    enabled: !!projectId,
  })

  const exportMutation = useMutation({
    mutationFn: (format: string) => exportApi.exportProject(projectId!, format),
    onSuccess: (res) => {
      toast.success(`Exported as ${res.data.format}`)
    },
    onError: () => {
      toast.error('Export failed')
    },
  })

  return (
    <div className="h-screen flex flex-col bg-gray-900 text-white">
      {/* Header */}
      <div className="bg-gray-800 border-b border-gray-700 px-6 py-4 flex items-center justify-between">
        <div className="flex items-center gap-4">
          <Link
            to={`/project/${projectId}`}
            className="p-2 hover:bg-gray-700 rounded-lg"
          >
            <ArrowLeftIcon className="w-5 h-5" />
          </Link>
          <div>
            <h1 className="font-semibold">{project?.name} - Timeline</h1>
            <p className="text-sm text-gray-400">
              {timelineInfo?.duration_timecode || '00:00:00:00'} - {timelineInfo?.clip_count || 0} clips
            </p>
          </div>
        </div>
        <div className="flex gap-3">
          <select
            onChange={(e) => e.target.value && exportMutation.mutate(e.target.value)}
            className="bg-gray-700 border-gray-600 rounded-lg px-3 py-2 text-sm"
          >
            <option value="">Export as...</option>
            <option value="mp4">MP4 Video</option>
            <option value="mov">MOV Video</option>
            <option value="premiere_xml">Premiere XML</option>
            <option value="final_cut_xml">Final Cut XML</option>
            <option value="davinci_edl">DaVinci EDL</option>
          </select>
          <button className="bg-primary-600 text-white px-4 py-2 rounded-lg flex items-center gap-2">
            <ArrowDownTrayIcon className="w-5 h-5" />
            Export
          </button>
        </div>
      </div>

      {/* Preview Area */}
      <div className="flex-1 flex">
        {/* Video Preview */}
        <div className="flex-1 p-6 flex flex-col">
          <div className="flex-1 bg-black rounded-lg flex items-center justify-center">
            <span className="text-gray-600">Preview Area</span>
          </div>

          {/* Playback Controls */}
          <div className="mt-4 flex items-center justify-center gap-4">
            <button
              onClick={() => setPlaying(!playing)}
              className="p-3 bg-gray-700 rounded-full hover:bg-gray-600"
            >
              <PlayIcon className="w-6 h-6" />
            </button>
          </div>
        </div>

        {/* Scene List */}
        <div className="w-80 bg-gray-800 border-l border-gray-700 overflow-y-auto">
          <div className="p-4">
            <h2 className="font-medium mb-4">Scenes</h2>
            <div className="space-y-2">
              {scenes?.map((scene: Scene) => (
                <div
                  key={scene.id}
                  className="p-3 bg-gray-700 rounded-lg"
                >
                  <div className="font-medium text-sm">{scene.name}</div>
                  <div className="text-xs text-gray-400 mt-1">
                    {scene.shotCount} shots
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Timeline Tracks */}
      <div className="h-48 bg-gray-800 border-t border-gray-700">
        <div className="p-4">
          {/* Video Track */}
          <div className="mb-3">
            <div className="flex items-center gap-2 mb-2">
              <span className="text-xs text-gray-400 w-16">Video 1</span>
              <div className="flex-1 h-12 bg-gray-700 rounded flex gap-1 p-1">
                {scenes?.map((scene: Scene, i: number) => (
                  <div
                    key={scene.id}
                    className="h-full bg-primary-600 rounded"
                    style={{ width: `${100 / (scenes?.length || 1)}%` }}
                  >
                    <span className="text-xs p-1 truncate block">{scene.name}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Audio Track */}
          <div>
            <div className="flex items-center gap-2">
              <span className="text-xs text-gray-400 w-16 flex items-center gap-1">
                <SpeakerWaveIcon className="w-3 h-3" />
                Audio
              </span>
              <div className="flex-1 h-8 bg-gray-700 rounded">
                <div className="h-full bg-green-600/50 rounded"></div>
              </div>
            </div>
          </div>
        </div>

        {/* Time Ruler */}
        <div className="px-4">
          <div className="ml-16 border-t border-gray-600 flex justify-between text-xs text-gray-500 pt-1">
            <span>00:00</span>
            <span>00:15</span>
            <span>00:30</span>
            <span>00:45</span>
            <span>01:00</span>
          </div>
        </div>
      </div>
    </div>
  )
}
