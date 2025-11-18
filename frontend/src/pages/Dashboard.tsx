import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useForm } from 'react-hook-form'
import toast from 'react-hot-toast'
import { projectsApi } from '../services/api'
import { Project } from '../types'
import {
  PlusIcon,
  FolderIcon,
  DocumentTextIcon,
  PhotoIcon,
} from '@heroicons/react/24/outline'

export default function Dashboard() {
  const [showNewProject, setShowNewProject] = useState(false)
  const queryClient = useQueryClient()
  const { register, handleSubmit, reset } = useForm<{ name: string; description: string; genre: string }>()

  const { data: projects, isLoading } = useQuery({
    queryKey: ['projects'],
    queryFn: () => projectsApi.list().then((res) => res.data),
  })

  const createMutation = useMutation({
    mutationFn: (data: { name: string; description?: string; genre?: string }) =>
      projectsApi.create(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['projects'] })
      setShowNewProject(false)
      reset()
      toast.success('Project created')
    },
    onError: () => {
      toast.error('Failed to create project')
    },
  })

  const onSubmit = (data: { name: string; description: string; genre: string }) => {
    createMutation.mutate(data)
  }

  return (
    <div className="p-8">
      <div className="flex justify-between items-center mb-8">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Projects</h1>
          <p className="text-gray-600">Manage your pre-visualization projects</p>
        </div>
        <button
          onClick={() => setShowNewProject(true)}
          className="btn-primary flex items-center gap-2"
        >
          <PlusIcon className="w-5 h-5" />
          New Project
        </button>
      </div>

      {/* New Project Modal */}
      {showNewProject && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
          <div className="bg-white rounded-xl p-6 w-full max-w-md">
            <h2 className="text-xl font-bold mb-4">Create New Project</h2>
            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
              <div>
                <label className="block text-sm font-medium mb-1">Project Name</label>
                <input
                  {...register('name', { required: true })}
                  className="input w-full"
                  placeholder="My Film Project"
                />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1">Description</label>
                <textarea
                  {...register('description')}
                  className="input w-full"
                  rows={3}
                  placeholder="Brief description of your project"
                />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1">Genre</label>
                <select {...register('genre')} className="input w-full">
                  <option value="">Select genre</option>
                  <option value="drama">Drama</option>
                  <option value="comedy">Comedy</option>
                  <option value="action">Action</option>
                  <option value="thriller">Thriller</option>
                  <option value="horror">Horror</option>
                  <option value="romance">Romance</option>
                  <option value="scifi">Sci-Fi</option>
                  <option value="documentary">Documentary</option>
                  <option value="commercial">Commercial</option>
                </select>
              </div>
              <div className="flex gap-3 justify-end">
                <button
                  type="button"
                  onClick={() => setShowNewProject(false)}
                  className="btn-secondary"
                >
                  Cancel
                </button>
                <button type="submit" className="btn-primary">
                  Create Project
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Projects Grid */}
      {isLoading ? (
        <div className="text-center py-12">Loading...</div>
      ) : projects?.length === 0 ? (
        <div className="text-center py-12">
          <FolderIcon className="w-12 h-12 text-gray-400 mx-auto mb-4" />
          <h3 className="text-lg font-medium text-gray-900">No projects yet</h3>
          <p className="text-gray-600 mb-4">Create your first pre-visualization project</p>
          <button
            onClick={() => setShowNewProject(true)}
            className="btn-primary"
          >
            Create Project
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {projects?.map((project: Project) => (
            <Link
              key={project.id}
              to={`/project/${project.id}`}
              className="card hover:shadow-md transition-shadow"
            >
              <div className="flex items-start justify-between mb-4">
                <div className="w-10 h-10 bg-primary-100 rounded-lg flex items-center justify-center">
                  <FolderIcon className="w-6 h-6 text-primary-600" />
                </div>
                <span className={`text-xs px-2 py-1 rounded-full ${
                  project.status === 'completed'
                    ? 'bg-green-100 text-green-800'
                    : project.status === 'in_progress'
                    ? 'bg-blue-100 text-blue-800'
                    : 'bg-gray-100 text-gray-800'
                }`}>
                  {project.status}
                </span>
              </div>
              <h3 className="font-semibold text-gray-900 mb-1">{project.name}</h3>
              <p className="text-sm text-gray-600 line-clamp-2 mb-4">
                {project.description || 'No description'}
              </p>
              <div className="flex items-center gap-4 text-xs text-gray-500">
                {project.genre && (
                  <span className="flex items-center gap-1">
                    <DocumentTextIcon className="w-4 h-4" />
                    {project.genre}
                  </span>
                )}
                <span>{project.aspectRatio}</span>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  )
}
