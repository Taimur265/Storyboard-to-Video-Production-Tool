import { useAuthStore } from '../store/authStore'

export default function Settings() {
  const { user } = useAuthStore()

  return (
    <div className="p-8 max-w-3xl">
      <h1 className="text-2xl font-bold text-gray-900 mb-8">Settings</h1>

      {/* Profile */}
      <section className="card mb-6">
        <h2 className="text-lg font-semibold mb-4">Profile</h2>
        <div className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Full Name
            </label>
            <input
              type="text"
              value={user?.fullName || ''}
              readOnly
              className="input w-full"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Email
            </label>
            <input
              type="email"
              value={user?.email || ''}
              readOnly
              className="input w-full"
            />
          </div>
        </div>
      </section>

      {/* Subscription */}
      <section className="card mb-6">
        <h2 className="text-lg font-semibold mb-4">Subscription</h2>
        <div className="bg-gray-50 rounded-lg p-4">
          <div className="flex justify-between items-center">
            <div>
              <p className="font-medium">Free Plan</p>
              <p className="text-sm text-gray-500">10 shots per month</p>
            </div>
            <button className="btn-primary">Upgrade</button>
          </div>
        </div>
      </section>

      {/* Preferences */}
      <section className="card mb-6">
        <h2 className="text-lg font-semibold mb-4">Preferences</h2>
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <p className="font-medium">Default Video Quality</p>
              <p className="text-sm text-gray-500">Resolution for generated videos</p>
            </div>
            <select className="input">
              <option>1080p</option>
              <option>720p</option>
              <option>4K</option>
            </select>
          </div>
          <div className="flex items-center justify-between">
            <div>
              <p className="font-medium">Default Frame Rate</p>
              <p className="text-sm text-gray-500">FPS for generated videos</p>
            </div>
            <select className="input">
              <option>24 fps</option>
              <option>30 fps</option>
              <option>60 fps</option>
            </select>
          </div>
        </div>
      </section>

      {/* API Keys */}
      <section className="card">
        <h2 className="text-lg font-semibold mb-4">API Integration</h2>
        <p className="text-sm text-gray-500 mb-4">
          Connect external services for enhanced capabilities
        </p>
        <div className="space-y-3">
          <div className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
            <span>VEO API</span>
            <span className="text-sm text-green-600">Connected</span>
          </div>
          <div className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
            <span>OpenAI</span>
            <button className="text-sm text-primary-600">Connect</button>
          </div>
        </div>
      </section>
    </div>
  )
}
