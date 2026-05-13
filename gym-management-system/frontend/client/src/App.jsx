import React, { useContext } from 'react'
import { BrowserRouter, Routes, Route, Link } from 'react-router-dom'
import { AuthProvider, AuthContext } from './context/AuthContext'
import Login from './pages/Login'

function Home(){
  const { user, logout } = useContext(AuthContext)
  return (
    <div style={{padding:20}}>
      <h2>Welcome {user ? user.name : 'Guest'}</h2>
      <div style={{marginTop:12}}>
        {!user && <Link to="/login">Login</Link>}
        {user && <button onClick={logout}>Logout</button>}
      </div>
      <div style={{marginTop:20}}>
        {user && <div>Role: <strong>{user.role}</strong></div>}
      </div>
    </div>
  )
}

export default function App(){
  return (
    <AuthProvider>
      <BrowserRouter>
        <TopNav />
        <Routes>
          <Route path="/" element={<Home/>} />
          <Route path="/login" element={<Login/>} />
          <Route path="/members" element={<React.Suspense fallback={<div>Loading...</div>}><MembersLazy/></React.Suspense>} />
          <Route path="/dashboard" element={<React.Suspense fallback={<div>Loading...</div>}><DashboardLazy/></React.Suspense>} />
          <Route path="/payments" element={<React.Suspense fallback={<div>Loading...</div>}><PaymentsLazy/></React.Suspense>} />
          <Route path="/qr-scan" element={<React.Suspense fallback={<div>Loading...</div>}><QRScannerLazy/></React.Suspense>} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  )
}

const MembersLazy = React.lazy(() => import('./pages/Members'))
const PaymentsLazy = React.lazy(() => import('./pages/Payments'))
const DashboardLazy = React.lazy(() => import('./pages/Dashboard'))
const QRScannerLazy = React.lazy(() => import('./pages/QRScanner'))

function TopNav(){
  const { user } = React.useContext(AuthContext)
  return (
    <div style={{padding:12, borderBottom:'1px solid #eee'}}>
      <a href="/">Home</a> | <a href="/members">Members</a>
      {user && (<span> | <a href="/dashboard">Dashboard</a></span>)}
      {user && (user.role === 'trainer' || user.role === 'admin') && (<span> | <a href="/qr-scan">QR Scan</a></span>)}
      {user && user.role === 'admin' && (<span> | <a href="/payments">Payments</a></span>)}
      <span> | <a href="/login">Login</a></span>
    </div>
  )
}
