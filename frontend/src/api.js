const API_BASE_URL = ''

async function request(path, options = {}) {
  const token = localStorage.getItem('foodflow_token')
  const headers = new Headers(options.headers || {})
  if (options.body && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json')
  }
  if (token) {
    headers.set('Authorization', `Bearer ${token}`)
  }

  const response = await fetch(`${API_BASE_URL}${path}`, { ...options, headers })
  const payload = await response.json().catch(() => ({}))
  if (!response.ok) {
    const diagnostic = payload.detail ? `: ${payload.detail}` : ''
    const code = payload.code ? ` [${payload.code}]` : ''
    const error = new Error(`${payload.error || 'Something went wrong'}${code}${diagnostic}`)
    error.status = response.status
    error.payload = payload
    throw error
  }
  return payload
}

const json = (method, body) => ({ method, body: JSON.stringify(body) })

export const api = {
  login: (body) => request('/api/auth/login', json('POST', body)),
  register: (body) => request('/api/auth/register', json('POST', body)),
  me: () => request('/api/auth/me'),
  restaurants: () => request('/api/restaurants'),
  restaurant: (id) => request(`/api/restaurants/${id}`),
  createRestaurant: (body) => request('/api/restaurants', json('POST', body)),
  createMenuItem: (restaurantId, body) => request(`/api/restaurants/${restaurantId}/menu`, json('POST', body)),
  updateMenuItem: (restaurantId, itemId, body) => request(`/api/restaurants/${restaurantId}/menu/${itemId}`, json('PATCH', body)),
  orders: () => request('/api/orders'),
  createOrder: (body) => request('/api/orders', json('POST', body)),
  claimOrder: (id) => request(`/api/orders/${id}/claim`, json('POST', {})),
  updateOrderStatus: (id, status) => request(`/api/orders/${id}/status`, json('PATCH', { status })),
}

export function saveSession(payload) {
  const session = { token: payload.access_token, user: payload.user }
  localStorage.setItem('foodflow_token', session.token)
  localStorage.setItem('foodflow_user', JSON.stringify(session.user))
  localStorage.setItem('foodflow_role', session.user.role)
  return session
}

export function clearSession() {
  localStorage.removeItem('foodflow_token')
  localStorage.removeItem('foodflow_user')
  localStorage.removeItem('foodflow_role')
}

export function readSession() {
  const token = localStorage.getItem('foodflow_token')
  const savedUser = localStorage.getItem('foodflow_user')
  if (!token || !savedUser) return null
  try {
    return { token, user: JSON.parse(savedUser) }
  } catch {
    clearSession()
    return null
  }
}
