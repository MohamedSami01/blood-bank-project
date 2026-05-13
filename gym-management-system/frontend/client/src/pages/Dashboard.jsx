import React, { useEffect, useState, useContext } from 'react'
import api from '../services/api'
import { AuthContext } from '../context/AuthContext'
import { Chart as ChartJS, CategoryScale, LinearScale, BarElement, Title, Tooltip, Legend } from 'chart.js'
import { Bar } from 'react-chartjs-2'

ChartJS.register(CategoryScale, LinearScale, BarElement, Title, Tooltip, Legend)

export default function Dashboard(){
  const { user } = useContext(AuthContext)
  const [stats, setStats] = useState(null)
  const [revenue, setRevenue] = useState([])
  const [expiring, setExpiring] = useState({ expiring: [], expired: [] })

  useEffect(()=>{
    if(!user) return
    api.get('/dashboard/stats').then(r=> setStats(r.data.data)).catch(()=>{})
    api.get('/dashboard/revenue-monthly').then(r=> setRevenue(r.data.data)).catch(()=>{})
    api.get('/dashboard/expiring').then(r=> setExpiring(r.data.data)).catch(()=>{})
  }, [user])

  if(!user) return <div style={{padding:20}}>Please login</div>

  const labels = revenue.map(r => r.label)
  const data = {
    labels,
    datasets: [{ label: 'Revenue', data: revenue.map(r=>r.total), backgroundColor: 'rgba(75,192,192,0.6)' }]
  }

  return (
    <div style={{padding:20}}>
      <h3>Dashboard</h3>
      {stats && (
        <div style={{display:'flex', gap:12, marginTop:12}}>
          <Card title="Total Members" value={stats.totalMembers} />
          <Card title="Active Members" value={stats.activeMembers} />
          <Card title="Expired Members" value={stats.expiredMembers} highlight={stats.expiredMembers>0} />
          <Card title="This Month Income" value={stats.monthlyIncome} />
        </div>
      )}

      <div style={{marginTop:20}}>
        <h4>Monthly Revenue</h4>
        <div style={{maxWidth:900}}>
          <Bar data={data} />
        </div>
      </div>

      <div style={{marginTop:20}}>
        <h4>Expiring Members (next 3 days)</h4>
        <table className="table">
          <thead><tr><th>#</th><th>Name</th><th>Expiry</th></tr></thead>
          <tbody>
            {expiring.expiring.map((m,i)=> (
              <tr key={m._id}><td>{i+1}</td><td>{m.fullName}</td><td>{new Date(m.subscriptionExpiry).toLocaleDateString()}</td></tr>
            ))}
          </tbody>
        </table>

        <h4>Expired Members</h4>
        <table className="table">
          <thead><tr><th>#</th><th>Name</th><th>Expiry</th></tr></thead>
          <tbody>
            {expiring.expired.map((m,i)=> (
              <tr key={m._id} style={{background:'#ffe5e5'}}><td>{i+1}</td><td>{m.fullName}</td><td>{new Date(m.subscriptionExpiry).toLocaleDateString()}</td></tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

function Card({ title, value, highlight }){
  return (
    <div style={{flex:1, padding:12, border:'1px solid #eee', borderRadius:6, background: highlight ? '#fff5f5' : '#fff'}}>
      <div style={{fontSize:12, color:'#666'}}>{title}</div>
      <div style={{fontSize:22, marginTop:8}}>{value}</div>
    </div>
  )
}
