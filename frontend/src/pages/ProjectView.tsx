import { useState, useCallback } from 'react'
import { useParams, Link } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useDropzone } from 'react-dropzone'
import toast from 'react-hot-toast'
import { projectsApi, scenesApi } from '../services/api'
import { Scene } from '../types'
import {
  DocumentArrowUpIcon,
  PhotoIcon,
  FilmIcon,
  PlusIcon,
  PlayIcon,
  UserGroupIcon,
} from '@heroicons/react/24/outline'

export default function ProjectView() {
  const { projectId } = useParams<{ projectId: string }>()
  const [showImport, setShowImport] = useState(false)
  const queryClient = useQueryClient()

  const { data: project, isLoading: projectLoading } = useQuery({
    queryKey: ['project', projectId],
    queryFn: () => projectsApi.get(projectId!).then((res) => res.data),
    enabled: !!projectId,
  })

  const { data: scenes, isLoading: scenesLoading } = useQuery({
    queryKey: ['scenes', projectId],
    queryFn: () => scenesApi.list(projectId!).then((res) => res.data),
    enabled: !!projectId,
  })

  const importScriptMutation = useMutation({
    mutationFn: (file: File) => projectsApi.importScript(projectId!, file),
    onSuccess: (res) => {
      queryClient.invalidateQueries({ queryKey: ['scenes', projectId] })
      toast.success(`Imported ${res.data.scene_count} scenes`)
      setShowImport(false)
    },
    onError: () => {
      toast.error('Failed to import script')
    },
  })

  const importStoryboardMutation = useMutation({
    mutationFn: (files: File[]) => projectsApi.importStoryboard(projectId!, files),
    onSuccess: (res) => {
      toast.success(`Uploaded ${res.data.frames_uploaded} frames`)
      setShowImport(false)
    },
    onError: () => {
      toast.error('Failed to import storyboard')
    },
  })

  const onScriptDrop = useCallback((files: File[]) => {
    if (files[0]) {
      importScriptMutation.mutate(files[0])
    }
  }, [importScriptMutation])

  const onStoryboardDrop = useCallback((files: File[]) => {
    importStoryboardMutation.mutate(files)
  }, [importStoryboardMutation])

  const { getRootProps: getScriptProps, getInputProps: getScriptInput } = useDropzone({
    onDrop: onScriptDrop,
    accept: {
      'text/plain': ['.txt', '.fountain'],
      'application/pdf': ['.pdf'],
      'application/xml': ['.fdx'],
    },
    maxFiles: 1,
  })

  const { getRootProps: getStoryboardProps, getInputProps: getStoryboardInput } = useDropzone({
    onDrop: onStoryboardDrop,
    accept: {
      'image/*': ['.png', '.jpg', '.jpeg', '.webp'],
    },
  })

  if (projectLoading) {
    return <div className="p-8">Loading...</div>
  }

  return (
    <div className="p-8">
      {/* Header */}
      <div className="flex justify-between items-start mb-8">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">{project?.name}</h1>
          <p className="text-gray-600">{project?.description || 'No description'}</p>
        </div>
        <div className="flex gap-3">
          <button
            onClick={() => setShowImport(true)}
            className="btn-secondary flex items-center gap-2"
          >
            <DocumentArrowUpIcon className="w-5 h-5" />
            Import
          </button>
          <Link
            to={`/project/${projectId}/timeline`}
            className="btn-primary flex items-center gap-2"
          >
            <PlayIcon className="w-5 h-5" />
            Timeline
          </Link>
        </div>
      </div>

      {/* Quick Actions */}
      <div className="grid grid-cols-3 gap-4 mb-8">
        <Link
          to={`/project/${projectId}/characters`}
          className="card hover:shadow-md transition-shadow flex items-center gap-4"
        >
          <div className="w-10 h-10 bg-purple-100 rounded-lg flex items-center justify-center">
            <UserGroupIcon className="w-6 h-6 text-purple-600" />
          </div>
          <div>
            <h3 className="font-medium">Characters</h3>
            <p className="text-sm text-gray-500">Manage character profiles</p>
          </div>
        </Link>
        <Link
          to={`/project/${projectId}/timeline`}
          className="card hover:shadow-md transition-shadow flex items-center gap-4"
        >
          <div className="w-10 h-10 bg-blue-100 rounded-lg flex items-center justify-center">
            <FilmIcon className="w-6 h-6 text-blue-600" />
          </div>
          <div>
            <h3 className="font-medium">Timeline</h3>
            <p className="text-sm text-gray-500">Edit and preview sequence</p>
          </div>
        </Link>
        <div
          onClick={() => setShowImport(true)}
          className="card hover:shadow-md transition-shadow flex items-center gap-4 cursor-pointer"
        >
          <div className="w-10 h-10 bg-green-100 rounded-lg flex items-center justify-center">
            <DocumentArrowUpIcon className="w-6 h-6 text-green-600" />
          </div>
          <div>
            <h3 className="font-medium">Import</h3>
            <p className="text-sm text-gray-500">Script or storyboard</p>
          </div>
        </div>
      </div>

      {/* Scenes */}
      <div className="mb-6">
        <div className="flex justify-between items-center mb-4">
          <h2 className="text-lg font-semibold">Scenes</h2>
          <button className="btn-secondary flex items-center gap-2 text-sm">
            <PlusIcon className="w-4 h-4" />
            Add Scene
          </button>
        </div>

        {scenesLoading ? (
          <div>Loading scenes...</div>
        ) : scenes?.length === 0 ? (
          <div className="card text-center py-8">
            <FilmIcon className="w-12 h-12 text-gray-400 mx-auto mb-4" />
            <h3 className="font-medium text-gray-900 mb-2">No scenes yet</h3>
            <p className="text-gray-600 mb-4">Import a script or create scenes manually</p>
            <button
              onClick={() => setShowImport(true)}
              className="btn-primary"
            >
              Import Script
            </button>
          </div>
        ) : (
          <div className="space-y-3">
            {scenes?.map((scene: Scene) => (
              <Link
                key={scene.id}
                to={`/project/${projectId}/scene/${scene.id}`}
                className="card flex items-center gap-4 hover:shadow-md transition-shadow"
              >
                <div className="w-8 h-8 bg-gray-100 rounded flex items-center justify-center text-sm font-medium">
                  {scene.order + 1}
                </div>
                <div className="flex-1">
                  <h3 className="font-medium">{scene.name}</h3>
                  <p className="text-sm text-gray-500">
                    {scene.location && `${scene.location} - `}
                    {scene.timeOfDay || 'DAY'}
                    {scene.shotCount > 0 && ` - ${scene.shotCount} shots`}
                  </p>
                </div>
                {scene.mood && (
                  <span className="text-xs px-2 py-1 bg-gray-100 rounded">
                    {scene.mood}
                  </span>
                )}
              </Link>
            ))}
          </div>
        )}
      </div>

      {/* Import Modal */}
      {showImport && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
          <div className="bg-white rounded-xl p-6 w-full max-w-2xl">
            <h2 className="text-xl font-bold mb-6">Import Content</h2>

            <div className="grid grid-cols-2 gap-6">
              {/* Script Import */}
              <div>
                <h3 className="font-medium mb-3">Import Script</h3>
                <div
                  {...getScriptProps()}
                  className="border-2 border-dashed border-gray-300 rounded-lg p-8 text-center hover:border-primary-500 transition-colors cursor-pointer"
                >
                  <input {...getScriptInput()} />
                  <DocumentArrowUpIcon className="w-10 h-10 text-gray-400 mx-auto mb-3" />
                  <p className="text-sm text-gray-600">
                    Drop screenplay file here or click to browse
                  </p>
                  <p className="text-xs text-gray-500 mt-2">
                    Supports .fountain, .fdx, .pdf, .txt
                  </p>
                </div>
              </div>

              {/* Storyboard Import */}
              <div>
                <h3 className="font-medium mb-3">Import Storyboard</h3>
                <div
                  {...getStoryboardProps()}
                  className="border-2 border-dashed border-gray-300 rounded-lg p-8 text-center hover:border-primary-500 transition-colors cursor-pointer"
                >
                  <input {...getStoryboardInput()} />
                  <PhotoIcon className="w-10 h-10 text-gray-400 mx-auto mb-3" />
                  <p className="text-sm text-gray-600">
                    Drop storyboard frames here or click to browse
                  </p>
                  <p className="text-xs text-gray-500 mt-2">
                    Supports .png, .jpg, .webp
                  </p>
                </div>
              </div>
            </div>

            <div className="flex justify-end mt-6">
              <button
                onClick={() => setShowImport(false)}
                className="btn-secondary"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
