import { useCallback, useEffect, useState } from 'react'
import {
  ArrowRight,
  Bell,
  Check,
  ChevronRight,
  CircleAlert,
  Clock3,
  Coffee,
  History,
  LayoutDashboard,
  LogOut,
  MapPin,
  Minus,
  PackageCheck,
  Plus,
  RefreshCw,
  Search,
  ShoppingBag,
  Sparkles,
  Store,
  Truck,
  UserRound,
  Utensils,
  X,
} from 'lucide-react'
import { api, clearSession, readSession, saveSession } from './api'

const roleMeta = {
  customer: {
    label: 'Customer',
    noun: 'your next meal',
    description: 'Discover local favorites, then follow every handoff to your door.',
    icon: ShoppingBag,
    accent: 'bg-lime text-ink',
  },
  restaurant: {
    label: 'Restaurant',
    noun: 'your service desk',
    description: 'Keep the kitchen moving with a clear view of every order in motion.',
    icon: Store,
    accent: 'bg-sky text-moss',
  },
  delivery: {
    label: 'Delivery partner',
    noun: 'your route board',
    description: 'See ready pickups, claim a run, and close the loop with confidence.',
    icon: Truck,
    accent: 'bg-amber text-ink',
  },
}

const statusLabels = {
  PLACED: 'Placed',
  ACCEPTED: 'Accepted',
  PREPARING: 'Preparing',
  OUT_FOR_DELIVERY: 'Out for delivery',
  DELIVERED: 'Delivered',
  CANCELLED: 'Cancelled',
}

const statusStyles = {
  PLACED: 'bg-sand text-ink',
  ACCEPTED: 'bg-sky text-moss',
  PREPARING: 'bg-amber/25 text-[#856218]',
  OUT_FOR_DELIVERY: 'bg-lime text-ink',
  DELIVERED: 'bg-moss text-white',
  CANCELLED: 'bg-ember/15 text-ember',
}

function formatCurrency(value) {
  return `₹${Number(value || 0).toLocaleString('en-IN', { maximumFractionDigits: 2 })}`
}

function formatDate(value) {
  if (!value) return 'Just now'
  return new Intl.DateTimeFormat('en-IN', { day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit' }).format(new Date(value))
}

function cx(...classes) {
  return classes.filter(Boolean).join(' ')
}

const fallbackImages = {
  hero: '/images/hero-delivery.webp',
  restaurant: '/images/food-table.webp',
  dish: '/images/food-table.webp',
}

function imageForRestaurant(restaurant = {}) {
  if (restaurant.image) return restaurant.image
  const key = `${restaurant.restaurant_id || ''} ${restaurant.cuisine || ''}`.toLowerCase()
  if (key.includes('pizza') || key.includes('italian')) return '/images/pizza.webp'
  if (key.includes('coastal') || key.includes('seafood')) return '/images/seafood-spread.webp'
  if (key.includes('biryani') || key.includes('hyderabadi')) return '/images/biryani.webp'
  if (key.includes('bowl') || key.includes('healthy')) return '/images/indian-feast.webp'
  return fallbackImages.restaurant
}

function imageForItem(item = {}) {
  if (item.image) return item.image
  const key = `${item.menu_item_id || ''} ${item.name || ''} ${item.category || ''}`.toLowerCase()
  if (key.includes('biryani')) return '/images/biryani.webp'
  if (key.includes('pizza') || key.includes('garlic') || key.includes('tiramisu')) return '/images/pizza.webp'
  if (key.includes('fish') || key.includes('prawn') || key.includes('seafood')) return '/images/seafood-spread.webp'
  if (key.includes('salad') || key.includes('bowl') || key.includes('quinoa')) return '/images/indian-feast.webp'
  return fallbackImages.dish
}

function FoodImage({ src, alt, className, fallbackSrc = fallbackImages.dish }) {
  const [source, setSource] = useState(src || fallbackSrc)
  useEffect(() => setSource(src || fallbackSrc), [src, fallbackSrc])
  return <img src={source} alt={alt} className={className} loading="lazy" onError={() => setSource(fallbackSrc)} />
}

function StatusPill({ status }) {
  return <span className={cx('inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-[11px] font-bold', statusStyles[status] || 'bg-sand text-ink')}><span className="status-dot" />{statusLabels[status] || status}</span>
}

function Logo({ inverse = false }) {
  return <div className={cx('flex items-center gap-2.5', inverse ? 'text-white' : 'text-ink')}>
    <div className="grid h-9 w-9 place-items-center rounded-xl bg-lime text-ink shadow-card"><Utensils size={18} strokeWidth={2.5} /></div>
    <div><div className="font-display text-lg font-bold leading-none tracking-tight">foodflow</div><div className={cx('mt-1 text-[9px] font-bold uppercase tracking-[0.2em]', inverse ? 'text-white/45' : 'text-ink/45')}>eat. move. arrive.</div></div>
  </div>
}

function Field({ label, ...props }) {
  return <label className="block"><span className="mb-1.5 block text-xs font-semibold text-ink/65">{label}</span><input className="field" {...props} /></label>
}

function Toast({ message, onDismiss }) {
  if (!message) return null
  return <div className="fixed bottom-5 left-1/2 z-50 flex -translate-x-1/2 items-center gap-3 rounded-2xl bg-ink px-4 py-3 text-sm font-semibold text-white shadow-soft"><Check size={16} className="text-lime" />{message}<button onClick={onDismiss} aria-label="Dismiss notification" className="ml-2 text-white/50 hover:text-white"><X size={15} /></button></div>
}

function AuthPage({ onAuthenticated }) {
  const [mode, setMode] = useState('login')
  const [role, setRole] = useState('customer')
  const [form, setForm] = useState({ name: '', email: '', password: '' })
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  const update = (event) => setForm((current) => ({ ...current, [event.target.name]: event.target.value }))
  const submit = async (event) => {
    event.preventDefault()
    setBusy(true)
    setError('')
    try {
      const payload = mode === 'login' ? { email: form.email, password: form.password } : { ...form, role }
      const result = mode === 'login' ? await api.login(payload) : await api.register(payload)
      onAuthenticated(saveSession(result))
    } catch (requestError) {
      setError(requestError.message)
    } finally {
      setBusy(false)
    }
  }

  return <main className="grid min-h-screen bg-cream lg:grid-cols-[0.9fr_1.1fr]">
    <section className="mesh-bg relative hidden overflow-hidden p-10 lg:flex lg:flex-col lg:justify-between xl:p-14"><FoodImage src={fallbackImages.hero} alt="Food delivery handoff" className="absolute bottom-0 right-0 h-[48%] w-[48%] object-cover opacity-35 mix-blend-screen" fallbackSrc={fallbackImages.hero} />
      <div className="absolute -right-24 top-28 h-72 w-72 rounded-full border border-lime/20" /><div className="absolute -right-5 top-47 h-52 w-52 rounded-full border border-lime/10" />
      <Logo inverse />
      <div className="relative max-w-lg pb-10 text-white">
        <div className="mb-7 inline-flex items-center gap-2 rounded-full border border-white/15 bg-white/5 px-3 py-1.5 text-xs font-semibold text-white/65"><Sparkles size={14} className="text-lime" /> one order, one visible journey</div>
        <h1 className="font-display text-5xl font-bold leading-[1.03] tracking-[-0.045em] xl:text-6xl">Good food has a <span className="text-lime">story.</span> See all of it.</h1>
        <p className="mt-6 max-w-md text-base leading-7 text-white/60">FoodFlow brings kitchens, riders, and hungry people into the same calm, transparent rhythm.</p>
        <div className="mt-10 flex gap-8 border-t border-white/10 pt-6 text-sm text-white/55"><div><div className="font-display text-2xl font-bold text-white">3</div> connected roles</div><div><div className="font-display text-2xl font-bold text-white">1</div> visible timeline</div><div><div className="font-display text-2xl font-bold text-white">0</div> mystery handoffs</div></div>
      </div>
      <div className="text-xs text-white/35">Phase 2 workspace · connected to the Flask mock API</div>
    </section>

    <section className="grid min-h-screen place-items-center px-5 py-8 sm:px-8">
      <div className="w-full max-w-md animate-rise-in">
        <div className="mb-8 flex items-center justify-between lg:hidden"><Logo /><span className="text-xs font-semibold text-ink/45">Phase 2</span></div>
        <div className="mb-8"><div className="eyebrow">The order starts here</div><h2 className="mt-3 font-display text-4xl font-bold tracking-[-0.04em] text-ink">{mode === 'login' ? 'Welcome back.' : 'Make room at the table.'}</h2><p className="mt-3 text-sm leading-6 text-ink/55">{mode === 'login' ? 'Pick up where you left off — your active orders are waiting.' : 'Create a FoodFlow identity and choose the view that fits your role.'}</p></div>
        <div className="mb-6 grid grid-cols-2 rounded-xl bg-sand/60 p-1 text-sm font-semibold"><button className={cx('rounded-lg px-3 py-2.5 transition', mode === 'login' ? 'bg-white text-ink shadow-card' : 'text-ink/45')} onClick={() => { setMode('login'); setError('') }}>Sign in</button><button className={cx('rounded-lg px-3 py-2.5 transition', mode === 'register' ? 'bg-white text-ink shadow-card' : 'text-ink/45')} onClick={() => { setMode('register'); setError('') }}>Create account</button></div>
        <form className="space-y-4" onSubmit={submit}>
          {mode === 'register' && <Field label="Your name" name="name" value={form.name} onChange={update} placeholder="e.g. Ananya Rao" required />}
          <Field label="Email address" name="email" type="email" value={form.email} onChange={update} placeholder="you@example.com" required />
          <Field label="Password" name="password" type="password" value={form.password} onChange={update} placeholder="At least 8 characters" minLength={8} required />
          {mode === 'register' && <div><div className="mb-2 text-xs font-semibold text-ink/65">I am joining as a…</div><div className="grid grid-cols-3 gap-2">{Object.entries(roleMeta).map(([key, meta]) => { const Icon = meta.icon; return <button type="button" key={key} onClick={() => setRole(key)} className={cx('rounded-xl border px-2 py-3 text-center text-[11px] font-bold transition', role === key ? 'border-ink bg-ink text-white' : 'border-ink/10 bg-white text-ink/55 hover:border-ink/25')}><Icon size={16} className="mx-auto mb-1.5" />{meta.label}</button> })}</div></div>}
          {error && <div className="flex items-start gap-2 rounded-xl bg-ember/10 px-3 py-2.5 text-sm font-medium text-ember"><CircleAlert size={16} className="mt-0.5 shrink-0" />{error}</div>}
          <button className="primary-button mt-2 w-full py-3.5" disabled={busy}>{busy ? <RefreshCw size={16} className="animate-spin" /> : <ArrowRight size={16} />}{busy ? 'Connecting…' : mode === 'login' ? 'Enter FoodFlow' : 'Create my workspace'}</button>
        </form>
        <div className="mt-8 flex items-center justify-center gap-2 text-xs text-ink/40"><span className="status-dot text-lime" />Connected to local mock mode · No AWS keys required</div>
      </div>
    </section>
  </main>
}

function AppShell({ session, onLogout, onNotify }) {
  const meta = roleMeta[session.user.role] || roleMeta.customer
  const RoleIcon = meta.icon
  const [mobileOpen, setMobileOpen] = useState(false)
  const [refreshKey, setRefreshKey] = useState(0)
  const [resetting, setResetting] = useState(false)

  const refresh = () => setRefreshKey((current) => current + 1)
  const resetDemo = async () => {
    if (resetting) return
    setResetting(true)
    try {
      const response = await fetch('/api/reset-demo', { method: 'POST' })
      const payload = await response.json().catch(() => ({}))
      if (!response.ok) throw new Error(payload.error || 'Unable to reset demo data')
      window.location.reload()
    } catch (error) {
      setResetting(false)
      onNotify(error.message)
    }
  }
  const dashboard = session.user.role === 'customer'
    ? <CustomerDashboard user={session.user} onNotify={onNotify} refreshKey={refreshKey} />
    : session.user.role === 'restaurant'
      ? <RestaurantDashboard user={session.user} onNotify={onNotify} refreshKey={refreshKey} />
      : <DeliveryDashboard user={session.user} onNotify={onNotify} refreshKey={refreshKey} />

  return <div className="min-h-screen bg-cream text-ink">
    <aside className={cx('fixed inset-y-0 left-0 z-40 flex w-[260px] flex-col bg-ink px-5 py-6 text-white transition-transform lg:translate-x-0', mobileOpen ? 'translate-x-0' : '-translate-x-full')}>
      <div className="flex items-center justify-between"><Logo inverse /><button className="text-white/50 lg:hidden" onClick={() => setMobileOpen(false)} aria-label="Close menu"><X size={19} /></button></div>
      <div className="mt-12"><div className="mb-3 px-3 text-[10px] font-bold uppercase tracking-[0.2em] text-white/30">Workspace</div><div className="flex items-center gap-3 rounded-2xl bg-white/10 px-3 py-3"><div className={cx('grid h-10 w-10 shrink-0 place-items-center rounded-xl', meta.accent)}><RoleIcon size={19} /></div><div className="min-w-0"><div className="truncate text-sm font-bold">{session.user.name}</div><div className="mt-0.5 text-xs text-white/45">{meta.label}</div></div></div></div>
      <nav className="mt-8 space-y-1"><div className="flex items-center gap-3 rounded-xl bg-lime px-3 py-3 text-sm font-bold text-ink"><LayoutDashboard size={17} />Overview</div><div className="flex items-center gap-3 rounded-xl px-3 py-3 text-sm font-medium text-white/45"><Bell size={17} />Live updates<span className="ml-auto rounded-full bg-white/10 px-2 py-0.5 text-[10px]">SNS</span></div></nav>
      <div className="mt-auto"><div className="mb-5 rounded-2xl border border-white/10 bg-white/5 p-4"><div className="mb-2 flex items-center gap-2 text-xs font-semibold text-white/65"><span className="status-dot text-lime" />API connected</div><p className="text-[11px] leading-5 text-white/35">Mock mode mirrors the AWS repository and SNS event flow.</p></div><div className="space-y-1"><button onClick={resetDemo} disabled={resetting} className="flex w-full items-center gap-3 rounded-xl px-3 py-3 text-sm font-semibold text-amber/80 transition hover:bg-white/10 hover:text-amber disabled:opacity-50"><RefreshCw size={17} className={resetting ? 'animate-spin' : ''} />{resetting ? 'Resetting demo…' : 'Reset demo data'}</button><button onClick={onLogout} className="flex w-full items-center gap-3 rounded-xl px-3 py-3 text-sm font-semibold text-white/55 transition hover:bg-white/10 hover:text-white"><LogOut size={17} />Sign out</button></div></div>
    </aside>
    {mobileOpen && <button className="fixed inset-0 z-30 bg-ink/40 lg:hidden" onClick={() => setMobileOpen(false)} aria-label="Close navigation" />}
    <div className="lg:pl-[260px]"><header className="sticky top-0 z-20 flex h-[76px] items-center justify-between border-b border-ink/5 bg-cream/90 px-5 backdrop-blur sm:px-8"><div className="flex items-center gap-3"><button className="rounded-xl border border-ink/10 bg-white p-2 lg:hidden" onClick={() => setMobileOpen(true)} aria-label="Open menu"><Coffee size={18} /></button><div><div className="eyebrow hidden sm:block">{meta.noun}</div><h1 className="font-display text-xl font-bold tracking-[-0.03em] sm:text-2xl">{meta.label} dashboard</h1></div></div><div className="flex items-center gap-2 sm:gap-4"><button onClick={refresh} className="soft-button px-3" title="Refresh data"><RefreshCw size={16} /></button><div className="hidden h-8 w-px bg-ink/10 sm:block" /><div className="flex items-center gap-2 text-right"><div className="hidden sm:block"><div className="text-xs font-bold">{session.user.name}</div><div className="text-[10px] text-ink/45">{session.user.email}</div></div><div className={cx('grid h-9 w-9 place-items-center rounded-xl', meta.accent)}><UserRound size={17} /></div></div></div></header><main className="mx-auto max-w-[1440px] p-5 sm:p-8">{dashboard}</main></div>
  </div>
}

function PageIntro({ eyebrow, title, description, action }) {
  return <div className="mb-8 flex flex-col justify-between gap-5 md:flex-row md:items-end"><div><div className="eyebrow">{eyebrow}</div><h2 className="mt-2 font-display text-3xl font-bold tracking-[-0.04em] sm:text-4xl">{title}</h2><p className="mt-2 max-w-xl text-sm leading-6 text-ink/55">{description}</p></div>{action}</div>
}

function Metric({ label, value, icon: Icon, tone = 'bg-white' }) {
  return <div className={cx('panel flex items-center gap-3 p-4', tone)}><div className="grid h-10 w-10 place-items-center rounded-xl bg-ink/5 text-ink"><Icon size={18} /></div><div><div className="font-display text-xl font-bold">{value}</div><div className="text-[11px] font-semibold uppercase tracking-[0.12em] text-ink/45">{label}</div></div></div>
}

function EmptyState({ icon: Icon = Search, title, text, action }) {
  return <div className="panel grid min-h-[220px] place-items-center p-8 text-center"><div><div className="mx-auto mb-4 grid h-12 w-12 place-items-center rounded-2xl bg-sand text-ink/60"><Icon size={20} /></div><h3 className="font-display text-lg font-bold">{title}</h3><p className="mx-auto mt-2 max-w-sm text-sm leading-6 text-ink/50">{text}</p>{action && <div className="mt-4">{action}</div>}</div></div>
}

function OrderTimeline({ order }) {
  return <div className="mt-4 rounded-2xl bg-cream p-4"><div className="mb-3 flex items-center justify-between"><div className="text-xs font-bold uppercase tracking-[0.12em] text-ink/45">Status timeline</div><History size={15} className="text-ink/35" /></div><div className="space-y-3">{(order.status_history || []).map((entry, index) => <div className="flex items-start gap-3" key={`${entry.status}-${entry.at}-${index}`}><div className={cx('mt-0.5 grid h-5 w-5 shrink-0 place-items-center rounded-full', index === order.status_history.length - 1 ? 'bg-ink text-lime' : 'bg-white text-fern')}><Check size={12} strokeWidth={3} /></div><div className="flex min-w-0 flex-1 items-start justify-between gap-3"><div><div className="text-xs font-bold">{statusLabels[entry.status] || entry.status}</div><div className="mt-0.5 text-[11px] text-ink/45">{entry.actor_role ? `${entry.actor_role} · ` : ''}{formatDate(entry.at)}</div></div>{index === order.status_history.length - 1 && <span className="text-[10px] font-bold uppercase tracking-wider text-fern">Current</span>}</div></div>)}</div></div>
}

function OrderCard({ order, children, compact = false }) {
  return <article className={cx('panel p-5', compact ? 'animate-rise-in' : '')}><div className="flex items-start justify-between gap-3"><div><div className="flex flex-wrap items-center gap-2"><span className="font-display text-lg font-bold">#{order.order_id.replace('ord_', '').slice(0, 8)}</span><StatusPill status={order.status} /></div><div className="mt-1 text-xs text-ink/45">{formatDate(order.created_at)} · {order.items?.length || 0} item{order.items?.length === 1 ? '' : 's'}</div></div><div className="text-right"><div className="font-display text-lg font-bold">{formatCurrency(order.total)}</div><div className="text-[11px] text-ink/40">incl. delivery</div></div></div><div className="mt-4 flex flex-wrap gap-x-4 gap-y-1 text-xs text-ink/60">{(order.items || []).map((item) => <span key={item.menu_item_id}>{item.quantity}× {item.name}</span>)}</div>{order.delivery_address && <div className="mt-3 flex items-center gap-1.5 text-xs text-ink/45"><MapPin size={13} />{order.delivery_address}</div>}{children}</article>
}

function CustomerDashboard({ user, onNotify, refreshKey }) {
  const [restaurants, setRestaurants] = useState([])
  const [selectedId, setSelectedId] = useState('')
  const [selectedRestaurant, setSelectedRestaurant] = useState(null)
  const [orders, setOrders] = useState([])
  const [cart, setCart] = useState({})
  const [address, setAddress] = useState('')
  const [loading, setLoading] = useState(true)
  const [placing, setPlacing] = useState(false)
  const [searchQuery, setSearchQuery] = useState('')
  const [cuisineFilter, setCuisineFilter] = useState('')
  const [categoryFilter, setCategoryFilter] = useState('')

  const normalizedQuery = searchQuery.trim().toLowerCase()
  const cuisineOptions = [...new Set(restaurants.map((restaurant) => restaurant.cuisine).filter(Boolean))].sort()
  const filteredRestaurants = restaurants.filter((restaurant) => {
    const searchable = [restaurant.name, restaurant.cuisine, restaurant.description, restaurant.address].filter(Boolean).join(' ').toLowerCase()
    return (!normalizedQuery || searchable.includes(normalizedQuery)) && (!cuisineFilter || restaurant.cuisine === cuisineFilter)
  })
  const categoryOptions = [...new Set((selectedRestaurant?.menu || []).map((item) => item.category).filter(Boolean))].sort()
  const filteredMenuItems = (selectedRestaurant?.menu || []).filter((item) => {
    const searchable = [item.name, item.category, item.description].filter(Boolean).join(' ').toLowerCase()
    return (!normalizedQuery || searchable.includes(normalizedQuery)) && (!categoryFilter || item.category === categoryFilter)
  })

  const loadOrders = async () => {
    try { setOrders((await api.orders()).orders || []) } catch (error) { onNotify(error.message) }
  }
  useEffect(() => {
    let mounted = true
    setLoading(true)
    Promise.all([api.restaurants(), api.orders()]).then(([restaurantResult, orderResult]) => {
      if (!mounted) return
      const list = restaurantResult.restaurants || []
      setRestaurants(list)
      setSelectedId((current) => current || list[0]?.restaurant_id || '')
      setOrders(orderResult.orders || [])
    }).catch((error) => onNotify(error.message)).finally(() => mounted && setLoading(false))
    return () => { mounted = false }
  }, [onNotify, refreshKey])
  useEffect(() => {
    if (!selectedId) return
    api.restaurant(selectedId).then((result) => setSelectedRestaurant(result.restaurant)).catch((error) => onNotify(error.message))
  }, [selectedId, onNotify])
  useEffect(() => {
    if (filteredRestaurants.some((restaurant) => restaurant.restaurant_id === selectedId)) return
    setSelectedId(filteredRestaurants[0]?.restaurant_id || '')
  }, [filteredRestaurants, selectedId])

  const cartItems = Object.values(cart)
  const cartTotal = cartItems.reduce((total, entry) => total + Number(entry.item.price) * entry.quantity, 0)
  const activeOrders = orders.filter((order) => !['DELIVERED', 'CANCELLED'].includes(order.status))
  const addToCart = (item) => {
    const currentRestaurantId = cartItems[0]?.item.restaurant_id
    if (currentRestaurantId && currentRestaurantId !== selectedId) {
      setCart({})
      onNotify('Cart reset — FoodFlow orders stay with one kitchen at a time.')
    }
    setCart((current) => ({ ...current, [item.menu_item_id]: { item, quantity: (current[item.menu_item_id]?.quantity || 0) + 1 } }))
  }
  const adjustCart = (itemId, amount) => setCart((current) => {
    const nextQuantity = (current[itemId]?.quantity || 0) + amount
    if (nextQuantity <= 0) { const next = { ...current }; delete next[itemId]; return next }
    return { ...current, [itemId]: { ...current[itemId], quantity: nextQuantity } }
  })
  const placeOrder = async (event) => {
    event.preventDefault()
    if (!selectedId || !cartItems.length) return
    setPlacing(true)
    try {
      await api.createOrder({ restaurant_id: selectedId, items: cartItems.map(({ item, quantity }) => ({ menu_item_id: item.menu_item_id, quantity })), delivery_address: address })
      setCart({}); setAddress(''); await loadOrders(); onNotify('Order placed — the kitchen has it.')
    } catch (error) { onNotify(error.message) } finally { setPlacing(false) }
  }

  return <div className="animate-rise-in"><PageIntro eyebrow="Customer view" title={`Good to see you, ${user.name.split(' ')[0]}.`} description="Find something worth leaving the desk for, then follow it from kitchen counter to doorstep." action={<div className="flex items-center gap-2 rounded-full bg-white px-3 py-2 text-xs font-semibold text-ink/55 shadow-card"><span className="status-dot text-lime" />{activeOrders.length} active order{activeOrders.length === 1 ? '' : 's'}</div>} />
    <div className="mb-7 grid gap-3 sm:grid-cols-3"><Metric label="Active orders" value={activeOrders.length} icon={Clock3} tone="bg-lime/35" /><Metric label="Restaurants nearby" value={restaurants.length} icon={Store} /><Metric label="Past journeys" value={orders.filter((order) => ['DELIVERED', 'CANCELLED'].includes(order.status)).length} icon={History} /></div>
    <div className="grid gap-6 xl:grid-cols-[1.45fr_0.8fr]">
      <section>
        <div className="mb-4 flex flex-col gap-4">
          <div><div className="font-display text-xl font-bold">Explore kitchens</div><div className="text-sm text-ink/45">Search every restaurant and dish in the local food map.</div></div>
          <div className="grid gap-2 sm:grid-cols-[1fr_auto_auto]">
            <label className="flex items-center gap-2 rounded-xl border border-ink/10 bg-white px-3 py-2.5 text-sm text-ink/55 shadow-card"><Search size={16} /><input value={searchQuery} onChange={(event) => setSearchQuery(event.target.value)} className="w-full bg-transparent outline-none placeholder:text-ink/35" placeholder="Search restaurants, cuisines, or dishes" aria-label="Search restaurants and menu items" /></label>
            <select value={cuisineFilter} onChange={(event) => setCuisineFilter(event.target.value)} className="field min-w-0 py-2.5 text-sm sm:w-48" aria-label="Filter by cuisine"><option value="">All cuisines</option>{cuisineOptions.map((cuisine) => <option key={cuisine} value={cuisine}>{cuisine}</option>)}</select>
            <select value={categoryFilter} onChange={(event) => setCategoryFilter(event.target.value)} className="field min-w-0 py-2.5 text-sm sm:w-48" aria-label="Filter menu by category"><option value="">All categories</option>{categoryOptions.map((category) => <option key={category} value={category}>{category}</option>)}</select>
          </div>
        </div>
        {loading ? <div className="panel p-8 text-sm text-ink/50">Loading the local food map…</div> : restaurants.length === 0 ? <EmptyState icon={Store} title="No restaurants yet" text="Once a restaurant partner creates a storefront, it will appear here." /> : filteredRestaurants.length === 0 ? <EmptyState icon={Search} title="No kitchens match" text="Try a different search or clear the cuisine filter." action={<button className="soft-button" onClick={() => { setSearchQuery(''); setCuisineFilter(''); setCategoryFilter('') }}>Clear filters</button>} /> : <>
          <div className="mb-4 flex items-center justify-between"><div className="text-xs font-semibold text-ink/45">{filteredRestaurants.length} of {restaurants.length} kitchens</div>{selectedRestaurant && <div className="text-xs font-semibold text-ink/45">{filteredMenuItems.length} matching dish{filteredMenuItems.length === 1 ? '' : 'es'}</div>}</div>
          <div className="mb-4 flex gap-2 overflow-x-auto pb-1">{filteredRestaurants.map((restaurant) => <button key={restaurant.restaurant_id} onClick={() => { setSelectedId(restaurant.restaurant_id); setCategoryFilter('') }} className={cx('flex shrink-0 items-center gap-2 rounded-xl border px-2.5 py-2 text-left transition', selectedId === restaurant.restaurant_id ? 'border-ink bg-ink text-white' : 'border-ink/10 bg-white text-ink/65 hover:border-ink/25')}><FoodImage src={imageForRestaurant(restaurant)} alt="" className="h-9 w-9 rounded-lg object-cover" /><div><div className="text-sm font-bold">{restaurant.name}</div><div className={cx('mt-0.5 text-[10px]', selectedId === restaurant.restaurant_id ? 'text-white/55' : 'text-ink/40')}>{restaurant.cuisine || 'Local kitchen'} · {restaurant.rating ? `${restaurant.rating}★` : 'Open'}</div></div></button>)}</div>
          {selectedRestaurant && <div className="mb-4 flex items-center gap-3"><FoodImage src={imageForRestaurant(selectedRestaurant)} alt={selectedRestaurant.name} className="h-16 w-20 shrink-0 rounded-2xl object-cover shadow-card" /><div className="min-w-0 flex-1"><div className="font-display text-xl font-bold">{selectedRestaurant.name}</div><div className="text-sm text-ink/45">{selectedRestaurant.description}</div></div><span className="hidden text-xs font-semibold text-ink/45 sm:block">{selectedRestaurant.prep_time_minutes ? `${selectedRestaurant.prep_time_minutes} min prep` : ''}</span></div>}
	          {selectedRestaurant && filteredMenuItems.length === 0 ? <EmptyState icon={Search} title="No dishes match" text="Try another dish search or clear the category filter." /> : selectedRestaurant && <div className="grid gap-4 sm:grid-cols-2">{filteredMenuItems.map((item) => <article key={item.menu_item_id} className="panel group flex flex-col justify-between overflow-hidden transition hover:-translate-y-1 hover:shadow-soft"><FoodImage src={imageForItem(item)} alt={item.name} className="h-40 w-full object-cover transition duration-300 group-hover:scale-[1.03]" /><div className="p-5"><div className="mb-4 flex items-start justify-between"><div className="grid h-11 w-11 place-items-center rounded-2xl bg-sky text-moss"><Utensils size={19} /></div><span className={cx('rounded-full px-2 py-1 text-[10px] font-bold', item.is_available ? 'bg-lime/40 text-moss' : 'bg-sand text-ink/45')}>{item.category || 'Menu'} · {item.is_available ? 'Available' : 'Sold out'}</span></div><h3 className="font-display text-lg font-bold">{item.name}</h3><p className="mt-1 text-sm leading-6 text-ink/50">{item.description || 'Prepared fresh when your order lands.'}</p><div className="mt-5 flex items-center justify-between"><span className="font-display text-lg font-bold">{formatCurrency(item.price)}</span><button className="lime-button px-3 py-2" onClick={() => addToCart(item)} disabled={!item.is_available}><Plus size={15} />Add</button></div></div></article>)}</div>}
        </>}
      </section>
      <aside className="space-y-5"><form onSubmit={placeOrder} className="panel p-5"><div className="mb-5 flex items-start justify-between"><div><div className="eyebrow">Your tray</div><h3 className="mt-1 font-display text-xl font-bold">Build this order</h3></div><div className="grid h-10 w-10 place-items-center rounded-xl bg-lime"><ShoppingBag size={18} /></div></div>{cartItems.length === 0 ? <div className="overflow-hidden rounded-2xl bg-cream text-center"><FoodImage src="/images/food-table.webp" alt="A table of shared dishes" className="h-28 w-full object-cover" /><div className="p-6"><ShoppingBag size={20} className="mx-auto text-ink/35" /><p className="mt-3 text-sm font-semibold text-ink/65">Your tray is waiting.</p><p className="mt-1 text-xs leading-5 text-ink/45">Add a dish from the kitchen menu and it will show up here.</p></div></div> : <><div className="space-y-3">{cartItems.map(({ item, quantity }) => <div className="flex items-center gap-3" key={item.menu_item_id}><FoodImage src={imageForItem(item)} alt="" className="h-9 w-9 shrink-0 rounded-xl object-cover" /><div className="min-w-0 flex-1"><div className="truncate text-xs font-bold">{item.name}</div><div className="mt-0.5 text-[11px] text-ink/45">{formatCurrency(item.price)} each</div></div><div className="flex items-center gap-1 rounded-lg bg-cream p-1"><button type="button" onClick={() => adjustCart(item.menu_item_id, -1)} className="grid h-6 w-6 place-items-center text-ink/50 hover:text-ink"><Minus size={12} /></button><span className="w-4 text-center text-xs font-bold">{quantity}</span><button type="button" onClick={() => adjustCart(item.menu_item_id, 1)} className="grid h-6 w-6 place-items-center text-ink/50 hover:text-ink"><Plus size={12} /></button></div></div>)}</div><div className="my-5 h-px bg-ink/10" /><div className="mb-3 flex items-center justify-between"><span className="text-sm text-ink/55">Subtotal</span><span className="font-bold">{formatCurrency(cartTotal)}</span></div><div className="mb-5 flex items-center justify-between"><span className="text-sm text-ink/55">Delivery fee</span><span className="font-bold">{formatCurrency(40)}</span></div><div className="mb-4"><Field label="Delivery address" value={address} onChange={(event) => setAddress(event.target.value)} placeholder="Hostel Block A, room 204" /></div><button className="primary-button w-full" disabled={placing}>{placing ? <RefreshCw size={15} className="animate-spin" /> : <ArrowRight size={15} />}{placing ? 'Sending to kitchen…' : `Place order · ${formatCurrency(cartTotal + 40)}`}</button></>}</form></aside>
    </div>
    <section className="mt-10"><div className="mb-4 flex items-end justify-between"><div><div className="eyebrow">Your journeys</div><h3 className="mt-1 font-display text-2xl font-bold">Order history</h3></div><span className="text-xs font-semibold text-ink/40">{orders.length} total</span></div>{orders.length === 0 ? <EmptyState icon={History} title="Your timeline is empty" text="Placed orders will appear here with every kitchen and delivery handoff." /> : <div className="grid gap-4 lg:grid-cols-2">{orders.map((order) => <OrderCard key={order.order_id} order={order}><OrderTimeline order={order} /></OrderCard>)}</div>}</section>
  </div>
}

function RestaurantDashboard({ user, onNotify, refreshKey }) {
  const [restaurants, setRestaurants] = useState([])
  const [restaurant, setRestaurant] = useState(null)
  const [orders, setOrders] = useState([])
  const [menuForm, setMenuForm] = useState({ name: '', description: '', price: '' })
  const [setupForm, setSetupForm] = useState({ name: '', cuisine: '', address: '' })
  const [busy, setBusy] = useState(false)

  const load = useCallback(async () => {
      try {
        const [restaurantResult, orderResult] = await Promise.all([api.restaurants(), api.orders()])
        const mine = (restaurantResult.restaurants || []).filter((item) => item.owner_id === user.user_id)
        setRestaurants(mine); setOrders(orderResult.orders || [])
        if (mine[0]) { const detail = await api.restaurant(mine[0].restaurant_id); setRestaurant(detail.restaurant) }
      } catch (error) { onNotify(error.message) }
  }, [onNotify, user.user_id])
  useEffect(() => { load() }, [load, refreshKey])

  const createRestaurant = async (event) => {
    event.preventDefault(); setBusy(true)
    try { await api.createRestaurant(setupForm); await load(); onNotify('Your storefront is live.') } catch (error) { onNotify(error.message) } finally { setBusy(false) }
  }
  const createMenu = async (event) => {
    event.preventDefault(); if (!restaurant) return
    setBusy(true)
    try { await api.createMenuItem(restaurant.restaurant_id, { ...menuForm, price: Number(menuForm.price) }); setMenuForm({ name: '', description: '', price: '' }); await load(); onNotify('Menu item added.') } catch (error) { onNotify(error.message) } finally { setBusy(false) }
  }
  const updateItem = async (item, body) => {
    try { await api.updateMenuItem(restaurant.restaurant_id, item.menu_item_id, body); await load(); onNotify(body.is_available === false ? 'Item marked unavailable.' : 'Menu updated.') } catch (error) { onNotify(error.message) }
  }
  const advance = async (order, status) => {
    try { await api.updateOrderStatus(order.order_id, status); await load(); onNotify(`Order moved to ${statusLabels[status].toLowerCase()}.`) } catch (error) { onNotify(error.message) }
  }
  const incoming = orders.filter((order) => restaurant && order.restaurant_id === restaurant.restaurant_id)
  const nextStatus = { PLACED: 'ACCEPTED', ACCEPTED: 'PREPARING', PREPARING: 'OUT_FOR_DELIVERY' }

  if (!restaurant && restaurants.length === 0) return <div className="animate-rise-in"><PageIntro eyebrow="Restaurant setup" title="Open your kitchen." description="Create a storefront once, then FoodFlow will give your team a live order board and a menu that stays easy to change." /><div className="mx-auto max-w-2xl"><form className="panel grid gap-4 p-6 sm:grid-cols-2 sm:p-8" onSubmit={createRestaurant}><div className="sm:col-span-2"><div className="mb-1 font-display text-xl font-bold">Tell hungry people where you are</div><p className="text-sm text-ink/50">This becomes the restaurant card customers browse.</p></div><Field label="Restaurant name" value={setupForm.name} onChange={(event) => setSetupForm({ ...setupForm, name: event.target.value })} placeholder="Maya Meals" required /><Field label="Cuisine" value={setupForm.cuisine} onChange={(event) => setSetupForm({ ...setupForm, cuisine: event.target.value })} placeholder="Contemporary Indian" /><div className="sm:col-span-2"><Field label="Address" value={setupForm.address} onChange={(event) => setSetupForm({ ...setupForm, address: event.target.value })} placeholder="Campus Road, Block 4" required /></div><div className="sm:col-span-2"><button className="primary-button w-full sm:w-auto" disabled={busy}>{busy ? <RefreshCw size={15} className="animate-spin" /> : <Store size={15} />}Create storefront</button></div></form></div></div>

  return <div className="animate-rise-in"><PageIntro eyebrow="Restaurant view" title={restaurant?.name || 'Your kitchen.'} description="Make the next handoff obvious. Keep the menu fresh, accept the rush, and dispatch when the bag is ready." action={<button onClick={load} className="soft-button"><RefreshCw size={15} />Refresh board</button>} /><div className="mb-7 grid gap-3 sm:grid-cols-3"><Metric label="Incoming orders" value={incoming.filter((order) => !['DELIVERED', 'CANCELLED'].includes(order.status)).length} icon={Bell} tone="bg-sky" /><Metric label="Menu items" value={restaurant?.menu?.length || 0} icon={Utensils} /><Metric label="Dispatched today" value={incoming.filter((order) => order.status === 'OUT_FOR_DELIVERY').length} icon={Truck} tone="bg-lime/35" /></div><div className="grid gap-6 xl:grid-cols-[0.88fr_1.12fr]"><section className="space-y-5"><div className="panel p-5"><div className="mb-5 flex items-start justify-between"><div><div className="eyebrow">Menu studio</div><h3 className="mt-1 font-display text-xl font-bold">Keep it appetizing</h3></div><div className="grid h-10 w-10 place-items-center rounded-xl bg-sky text-moss"><Utensils size={18} /></div></div><form className="space-y-3" onSubmit={createMenu}><Field label="Dish name" value={menuForm.name} onChange={(event) => setMenuForm({ ...menuForm, name: event.target.value })} placeholder="Tandoori grain bowl" required /><Field label="Price (₹)" type="number" min="0" step="0.01" value={menuForm.price} onChange={(event) => setMenuForm({ ...menuForm, price: event.target.value })} placeholder="249" required /><label className="block"><span className="mb-1.5 block text-xs font-semibold text-ink/65">Description</span><textarea className="field min-h-[78px] resize-none" value={menuForm.description} onChange={(event) => setMenuForm({ ...menuForm, description: event.target.value })} placeholder="A short reason to choose this dish." /></label><button className="primary-button w-full" disabled={busy}><Plus size={15} />Add menu item</button></form></div><div className="panel p-5"><div className="mb-4 flex items-center justify-between"><div><div className="eyebrow">Live menu</div><h3 className="mt-1 font-display text-xl font-bold">Your current offering</h3></div><span className="text-xs font-semibold text-ink/40">{restaurant?.menu?.length || 0} dishes</span></div><div className="space-y-2">{(restaurant?.menu || []).map((item) => <div key={item.menu_item_id} className="flex items-center gap-3 rounded-2xl bg-cream p-3"><FoodImage src={imageForItem(item)} alt="" className="h-9 w-9 shrink-0 rounded-xl object-cover" /><div className="min-w-0 flex-1"><div className="truncate text-sm font-bold">{item.name}</div><div className="text-xs text-ink/45">{formatCurrency(item.price)}</div></div><button onClick={() => updateItem(item, { is_available: !item.is_available })} className={cx('rounded-lg px-2.5 py-1.5 text-[10px] font-bold', item.is_available ? 'bg-lime/45 text-moss' : 'bg-sand text-ink/45')}>{item.is_available ? 'Available' : 'Hidden'}</button></div>)}{!restaurant?.menu?.length && <p className="py-4 text-center text-sm text-ink/45">Add your first dish above.</p>}</div></div></section><section><div className="mb-4 flex items-end justify-between"><div><div className="eyebrow">Order rail</div><h3 className="mt-1 font-display text-xl font-bold">What needs your attention</h3></div><span className="text-xs font-semibold text-ink/40">{incoming.length} total</span></div>{incoming.length === 0 ? <EmptyState icon={PackageCheck} title="No incoming orders" text="When a customer places an order, the kitchen queue will appear here." /> : <div className="space-y-4">{incoming.map((order) => <OrderCard compact key={order.order_id} order={order}><div className="mt-4 flex flex-wrap items-center gap-2 border-t border-ink/5 pt-4">{nextStatus[order.status] && <button onClick={() => advance(order, nextStatus[order.status])} className="primary-button px-3 py-2 text-xs"><ChevronRight size={14} />Move to {statusLabels[nextStatus[order.status]]}</button>}{['PLACED', 'ACCEPTED', 'PREPARING'].includes(order.status) && <button onClick={() => advance(order, 'CANCELLED')} className="soft-button px-3 py-2 text-xs text-ember"><X size={14} />Cancel</button>}{order.status === 'OUT_FOR_DELIVERY' && <span className="flex items-center gap-1.5 text-xs font-semibold text-fern"><Truck size={14} />Waiting for a delivery partner</span>}{order.status === 'DELIVERED' && <span className="flex items-center gap-1.5 text-xs font-semibold text-moss"><Check size={14} />Journey complete</span>}</div></OrderCard>)}</div>}</section></div></div>
}

function DeliveryDashboard({ user, onNotify, refreshKey }) {
  const [orders, setOrders] = useState([])
  const [busyId, setBusyId] = useState('')
  const load = useCallback(async () => { try { setOrders((await api.orders()).orders || []) } catch (error) { onNotify(error.message) } }, [onNotify])
  useEffect(() => { load() }, [load, refreshKey])
  const ready = orders.filter((order) => order.status === 'OUT_FOR_DELIVERY' && (!order.delivery_partner_id || order.delivery_partner_id === user.user_id))
  const mine = orders.filter((order) => order.delivery_partner_id === user.user_id && !['DELIVERED', 'CANCELLED'].includes(order.status))
  const claim = async (order) => { setBusyId(order.order_id); try { await api.claimOrder(order.order_id); await load(); onNotify('Route claimed. You own the next handoff.') } catch (error) { onNotify(error.message) } finally { setBusyId('') } }
  const deliver = async (order) => { setBusyId(order.order_id); try { await api.updateOrderStatus(order.order_id, 'DELIVERED'); await load(); onNotify('Marked delivered. Nice work.') } catch (error) { onNotify(error.message) } finally { setBusyId('') } }

  return <div className="animate-rise-in"><PageIntro eyebrow="Delivery view" title="The route board is clear." description="Claim a ready order, keep the customer in the loop, and close the run when the handoff is complete." action={<button onClick={load} className="soft-button"><RefreshCw size={15} />Refresh queue</button>} /><div className="mb-7 grid gap-3 sm:grid-cols-3"><Metric label="Ready for pickup" value={ready.length} icon={PackageCheck} tone="bg-lime/35" /><Metric label="My active routes" value={mine.length} icon={Truck} /><Metric label="Completed runs" value={orders.filter((order) => order.delivery_partner_id === user.user_id && order.status === 'DELIVERED').length} icon={Check} tone="bg-sky" /></div><div className="grid gap-6 xl:grid-cols-[1.05fr_0.95fr]"><section><div className="mb-4 flex items-end justify-between"><div><div className="eyebrow">Pickup queue</div><h3 className="mt-1 font-display text-2xl font-bold">Ready when you are</h3></div><span className="text-xs font-semibold text-ink/40">{ready.length} available</span></div>{ready.length === 0 ? <EmptyState icon={PackageCheck} title="No ready pickups" text="The kitchen will send an order here once it is packed and marked out for delivery." /> : <div className="space-y-4">{ready.map((order) => <OrderCard compact key={order.order_id} order={order}><div className="mt-4 border-t border-ink/5 pt-4"><button onClick={() => claim(order)} className="lime-button w-full sm:w-auto" disabled={busyId === order.order_id}>{busyId === order.order_id ? <RefreshCw size={15} className="animate-spin" /> : <Truck size={15} />}Claim this route</button></div></OrderCard>)}</div>}</section><section><div className="mb-4"><div className="eyebrow">My active routes</div><h3 className="mt-1 font-display text-2xl font-bold">Close the loop</h3></div>{mine.length === 0 ? <EmptyState icon={Truck} title="No route claimed" text="Your next claimed pickup will stay here until you mark it delivered." /> : <div className="space-y-4">{mine.map((order) => <OrderCard compact key={order.order_id} order={order}><div className="mt-4 border-t border-ink/5 pt-4"><button onClick={() => deliver(order)} className="primary-button w-full" disabled={busyId === order.order_id}>{busyId === order.order_id ? <RefreshCw size={15} className="animate-spin" /> : <Check size={15} />}Mark as delivered</button></div></OrderCard>)}</div>}</section></div></div>
}

export default function App() {
  const [session, setSession] = useState(readSession)
  const [toast, setToast] = useState('')
  const notify = (message) => { setToast(message); window.setTimeout(() => setToast(''), 4000) }
  const logout = () => { clearSession(); setSession(null) }
  return session ? <><AppShell session={session} onLogout={logout} onNotify={notify} /><Toast message={toast} onDismiss={() => setToast('')} /></> : <AuthPage onAuthenticated={setSession} />
}
