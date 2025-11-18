import { useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useForm } from 'react-hook-form'
import toast from 'react-hot-toast'
import { charactersApi } from '../services/api'
import { Character } from '../types'
import {
  ArrowLeftIcon,
  PlusIcon,
  UserCircleIcon,
  PhotoIcon,
} from '@heroicons/react/24/outline'

interface CharacterForm {
  name: string
  description: string
  age: string
  gender: string
  hairColor: string
  eyeColor: string
  build: string
}

export default function Characters() {
  const { projectId } = useParams<{ projectId: string }>()
  const [showNew, setShowNew] = useState(false)
  const [selectedId, setSelectedId] = useState<string | null>(null)
  const queryClient = useQueryClient()
  const { register, handleSubmit, reset } = useForm<CharacterForm>()

  const { data: characters, isLoading } = useQuery({
    queryKey: ['characters', projectId],
    queryFn: () => charactersApi.list(projectId!).then((res) => res.data),
    enabled: !!projectId,
  })

  const createMutation = useMutation({
    mutationFn: (data: CharacterForm) =>
      charactersApi.create({
        project_id: projectId,
        name: data.name,
        description: data.description,
        age: data.age,
        gender: data.gender,
        hair_color: data.hairColor,
        eye_color: data.eyeColor,
        build: data.build,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['characters', projectId] })
      setShowNew(false)
      reset()
      toast.success('Character created')
    },
    onError: () => {
      toast.error('Failed to create character')
    },
  })

  const selected = characters?.find((c: Character) => c.id === selectedId)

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
          <h1 className="font-semibold">Characters</h1>
        </div>
        <button
          onClick={() => setShowNew(true)}
          className="btn-primary flex items-center gap-2"
        >
          <PlusIcon className="w-5 h-5" />
          Add Character
        </button>
      </div>

      {/* Content */}
      <div className="flex-1 flex overflow-hidden">
        {/* Character List */}
        <div className="w-80 border-r bg-gray-50 overflow-y-auto">
          <div className="p-4">
            {isLoading ? (
              <div>Loading...</div>
            ) : characters?.length === 0 ? (
              <div className="text-center py-8 text-gray-500">
                <UserCircleIcon className="w-12 h-12 mx-auto mb-3 text-gray-400" />
                <p>No characters yet</p>
              </div>
            ) : (
              <div className="space-y-2">
                {characters?.map((char: Character) => (
                  <div
                    key={char.id}
                    onClick={() => setSelectedId(char.id)}
                    className={`p-3 rounded-lg cursor-pointer transition-colors ${
                      selectedId === char.id
                        ? 'bg-primary-100 border-primary-500'
                        : 'bg-white hover:bg-gray-100'
                    } border`}
                  >
                    <div className="flex items-center gap-3">
                      {char.referenceImages[0] ? (
                        <img
                          src={char.referenceImages[0]}
                          alt=""
                          className="w-10 h-10 rounded-full object-cover"
                        />
                      ) : (
                        <div className="w-10 h-10 bg-gray-200 rounded-full flex items-center justify-center">
                          <UserCircleIcon className="w-6 h-6 text-gray-400" />
                        </div>
                      )}
                      <div>
                        <p className="font-medium">{char.name}</p>
                        <p className="text-xs text-gray-500">
                          {char.age && `${char.age}, `}
                          {char.gender}
                        </p>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Character Details */}
        <div className="flex-1 overflow-y-auto">
          {selected ? (
            <div className="p-6">
              <div className="flex gap-6 mb-6">
                <div className="w-32 h-32 bg-gray-100 rounded-lg flex items-center justify-center">
                  {selected.referenceImages[0] ? (
                    <img
                      src={selected.referenceImages[0]}
                      alt=""
                      className="w-full h-full object-cover rounded-lg"
                    />
                  ) : (
                    <PhotoIcon className="w-12 h-12 text-gray-400" />
                  )}
                </div>
                <div>
                  <h2 className="text-2xl font-bold">{selected.name}</h2>
                  <p className="text-gray-600 mt-1">{selected.description}</p>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-6">
                <div className="space-y-4">
                  <h3 className="font-medium">Physical Attributes</h3>
                  <div className="grid grid-cols-2 gap-4">
                    <div>
                      <label className="text-sm text-gray-500">Age</label>
                      <p>{selected.age || 'Not specified'}</p>
                    </div>
                    <div>
                      <label className="text-sm text-gray-500">Gender</label>
                      <p>{selected.gender || 'Not specified'}</p>
                    </div>
                    <div>
                      <label className="text-sm text-gray-500">Hair Color</label>
                      <p>{selected.hairColor || 'Not specified'}</p>
                    </div>
                    <div>
                      <label className="text-sm text-gray-500">Eye Color</label>
                      <p>{selected.eyeColor || 'Not specified'}</p>
                    </div>
                  </div>
                </div>

                <div>
                  <h3 className="font-medium mb-4">Reference Images</h3>
                  <div className="grid grid-cols-3 gap-2">
                    {selected.referenceImages.map((img, i) => (
                      <img
                        key={i}
                        src={img}
                        alt=""
                        className="aspect-square object-cover rounded"
                      />
                    ))}
                    <button className="aspect-square border-2 border-dashed border-gray-300 rounded flex items-center justify-center hover:border-primary-500">
                      <PlusIcon className="w-6 h-6 text-gray-400" />
                    </button>
                  </div>
                </div>
              </div>
            </div>
          ) : (
            <div className="h-full flex items-center justify-center text-gray-500">
              Select a character to view details
            </div>
          )}
        </div>
      </div>

      {/* New Character Modal */}
      {showNew && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
          <div className="bg-white rounded-xl p-6 w-full max-w-md">
            <h2 className="text-xl font-bold mb-4">New Character</h2>
            <form onSubmit={handleSubmit((data) => createMutation.mutate(data))} className="space-y-4">
              <div>
                <label className="block text-sm font-medium mb-1">Name</label>
                <input {...register('name', { required: true })} className="input w-full" />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1">Description</label>
                <textarea {...register('description')} className="input w-full" rows={2} />
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium mb-1">Age</label>
                  <input {...register('age')} className="input w-full" placeholder="e.g., 30s" />
                </div>
                <div>
                  <label className="block text-sm font-medium mb-1">Gender</label>
                  <select {...register('gender')} className="input w-full">
                    <option value="">Select</option>
                    <option value="male">Male</option>
                    <option value="female">Female</option>
                    <option value="non-binary">Non-binary</option>
                  </select>
                </div>
                <div>
                  <label className="block text-sm font-medium mb-1">Hair Color</label>
                  <input {...register('hairColor')} className="input w-full" />
                </div>
                <div>
                  <label className="block text-sm font-medium mb-1">Eye Color</label>
                  <input {...register('eyeColor')} className="input w-full" />
                </div>
              </div>
              <div className="flex gap-3 justify-end">
                <button type="button" onClick={() => setShowNew(false)} className="btn-secondary">
                  Cancel
                </button>
                <button type="submit" className="btn-primary">
                  Create
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}
