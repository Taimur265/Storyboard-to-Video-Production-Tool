import { useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import toast from 'react-hot-toast'
import { scenesApi, shotsApi, generationApi } from '../services/api'
import { Shot } from '../types'
import {
  ArrowLeftIcon,
  PlusIcon,
  PlayIcon,
  SparklesIcon,
  Cog6ToothIcon,
} from '@heroicons/react/24/outline'

export default function SceneEditor() {
  const { projectId, sceneId } = useParams<{ projectId: string; sceneId: string }>()
  const [selectedShot, setSelectedShot] = useState<string | null>(null)
  const queryClient = useQueryClient()

  const { data: scene } = useQuery({
    queryKey: ['scene', sceneId],
    queryFn: () => scenesApi.get(sceneId!).then((res) => res.data),
    enabled: !!sceneId,
  })

  const { data: shots, isLoading } = useQuery({
    queryKey: ['shots', sceneId],
    queryFn: () => shotsApi.list(sceneId!).then((res) => res.data),
    enabled: !!sceneId,
  })

  const planShotsMutation = useMutation({
    mutationFn: () => scenesApi.planShots(sceneId!),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['shots', sceneId] })
      toast.success('Shots planned successfully')
    },
    onError: () => {
      toast.error('Failed to plan shots')
    },
  })

  const generateMutation = useMutation({
    mutationFn: (shotId: string) => generationApi.generateShot(shotId),
    onSuccess: () => {
      toast.success('Generation started')
      queryClient.invalidateQueries({ queryKey: ['shots', sceneId] })
    },
    onError: () => {
      toast.error('Failed to start generation')
    },
  })

  const generateAllMutation = useMutation({
    mutationFn: (shotIds: string[]) => generationApi.generateBatch(shotIds),
    onSuccess: () => {
      toast.success('Batch generation started')
    },
    onError: () => {
      toast.error('Failed to start batch generation')
    },
  })

  const selected = shots?.find((s: Shot) => s.id === selectedShot)

  return (
    <div className="h-screen flex flex-col">
      {/* Header */}
      <div className="bg-white border-b px-6 py-4 flex items-center justify-between">
        <div className="flex items-center gap-4">
          <Link
            to={`/project/${projectId}`}
            className="p-2 hover:bg-gray-100 rounded-lg"
          >
            <ArrowLeftIcon className="w-5 h-5" />
          </Link>
          <div>
            <h1 className="font-semibold">{scene?.name}</h1>
            <p className="text-sm text-gray-500">
              {scene?.location} - {scene?.timeOfDay}
            </p>
          </div>
        </div>
        <div className="flex gap-3">
          <button
            onClick={() => planShotsMutation.mutate()}
            disabled={planShotsMutation.isPending}
            className="btn-secondary flex items-center gap-2"
          >
            <SparklesIcon className="w-5 h-5" />
            Auto-Plan Shots
          </button>
          {shots && shots.length > 0 && (
            <button
              onClick={() => {
                const ids = shots.map((s: Shot) => s.id)
                generateAllMutation.mutate(ids)
              }}
              disabled={generateAllMutation.isPending}
              className="btn-primary flex items-center gap-2"
            >
              <PlayIcon className="w-5 h-5" />
              Generate All
            </button>
          )}
        </div>
      </div>

      {/* Main Content */}
      <div className="flex-1 flex overflow-hidden">
        {/* Shots List */}
        <div className="w-80 border-r bg-gray-50 overflow-y-auto">
          <div className="p-4">
            <div className="flex justify-between items-center mb-4">
              <h2 className="font-medium">Shots</h2>
              <button className="p-1 hover:bg-gray-200 rounded">
                <PlusIcon className="w-5 h-5" />
              </button>
            </div>

            {isLoading ? (
              <div>Loading...</div>
            ) : shots?.length === 0 ? (
              <div className="text-center py-8 text-gray-500">
                <p className="mb-3">No shots yet</p>
                <button
                  onClick={() => planShotsMutation.mutate()}
                  className="btn-primary text-sm"
                >
                  Auto-Plan Shots
                </button>
              </div>
            ) : (
              <div className="space-y-2">
                {shots?.map((shot: Shot) => (
                  <div
                    key={shot.id}
                    onClick={() => setSelectedShot(shot.id)}
                    className={`p-3 rounded-lg cursor-pointer transition-colors ${
                      selectedShot === shot.id
                        ? 'bg-primary-100 border-primary-500'
                        : 'bg-white hover:bg-gray-100'
                    } border`}
                  >
                    <div className="flex items-center justify-between mb-2">
                      <span className="text-sm font-medium">{shot.name}</span>
                      {shot.isGenerated && (
                        <span className="text-xs bg-green-100 text-green-800 px-2 py-0.5 rounded">
                          Generated
                        </span>
                      )}
                    </div>
                    <div className="text-xs text-gray-500 space-y-1">
                      <p>{shot.shotType} - {shot.cameraMovement}</p>
                      <p>{shot.duration}s</p>
                    </div>
                    {shot.thumbnailUrl && (
                      <img
                        src={shot.thumbnailUrl}
                        alt=""
                        className="mt-2 rounded w-full h-20 object-cover"
                      />
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Shot Details */}
        <div className="flex-1 overflow-y-auto">
          {selected ? (
            <div className="p-6">
              <div className="flex justify-between items-start mb-6">
                <h2 className="text-xl font-semibold">{selected.name}</h2>
                <button
                  onClick={() => generateMutation.mutate(selected.id)}
                  disabled={generateMutation.isPending}
                  className="btn-primary flex items-center gap-2"
                >
                  <PlayIcon className="w-5 h-5" />
                  Generate
                </button>
              </div>

              {/* Preview */}
              {selected.generatedVideoUrl ? (
                <div className="mb-6">
                  <video
                    src={selected.generatedVideoUrl}
                    controls
                    className="w-full rounded-lg bg-black"
                  />
                </div>
              ) : (
                <div className="mb-6 bg-gray-900 rounded-lg aspect-video flex items-center justify-center">
                  <span className="text-gray-500">No preview available</span>
                </div>
              )}

              {/* Shot Settings */}
              <div className="grid grid-cols-2 gap-6">
                <div>
                  <h3 className="font-medium mb-3">Camera Settings</h3>
                  <div className="space-y-3">
                    <div>
                      <label className="text-sm text-gray-500">Shot Type</label>
                      <p className="font-medium">{selected.shotType}</p>
                    </div>
                    <div>
                      <label className="text-sm text-gray-500">Camera Movement</label>
                      <p className="font-medium">{selected.cameraMovement}</p>
                    </div>
                    <div>
                      <label className="text-sm text-gray-500">Duration</label>
                      <p className="font-medium">{selected.duration}s</p>
                    </div>
                  </div>
                </div>

                <div>
                  <h3 className="font-medium mb-3">Content</h3>
                  <div className="space-y-3">
                    <div>
                      <label className="text-sm text-gray-500">Description</label>
                      <p>{selected.description || 'No description'}</p>
                    </div>
                    {selected.dialogue && (
                      <div>
                        <label className="text-sm text-gray-500">Dialogue</label>
                        <p>"{selected.dialogue}"</p>
                      </div>
                    )}
                  </div>
                </div>
              </div>

              {/* Generation Prompt */}
              <div className="mt-6">
                <h3 className="font-medium mb-3">Generation Prompt</h3>
                <textarea
                  value={selected.prompt || ''}
                  readOnly
                  className="input w-full h-32"
                  placeholder="No prompt generated yet"
                />
              </div>
            </div>
          ) : (
            <div className="h-full flex items-center justify-center text-gray-500">
              Select a shot to view details
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
