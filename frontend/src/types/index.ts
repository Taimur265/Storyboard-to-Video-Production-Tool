export interface User {
  id: string
  email: string
  fullName: string
  isActive: boolean
  role: string
}

export interface Project {
  id: string
  name: string
  description?: string
  status: string
  genre?: string
  aspectRatio: string
  createdAt: string
  updatedAt: string
}

export interface Scene {
  id: string
  projectId: string
  name: string
  description?: string
  order: number
  location?: string
  timeOfDay?: string
  mood?: string
  shotCount: number
}

export interface Shot {
  id: string
  sceneId: string
  name: string
  description?: string
  order: number
  shotType: string
  cameraMovement: string
  duration: number
  dialogue?: string
  prompt?: string
  generatedVideoUrl?: string
  thumbnailUrl?: string
  isGenerated: boolean
}

export interface Character {
  id: string
  projectId: string
  name: string
  description?: string
  age?: string
  gender?: string
  hairColor?: string
  eyeColor?: string
  referenceImages: string[]
}

export interface GenerationJob {
  id: string
  shotId: string
  status: 'pending' | 'queued' | 'processing' | 'completed' | 'failed' | 'cancelled'
  progress: number
  createdAt: string
  generatedUrl?: string
}

export interface Team {
  id: string
  name: string
  description?: string
  memberCount: number
}

export interface TeamMember {
  id: string
  userId: string
  email: string
  fullName: string
  role: string
  joinedAt: string
}
