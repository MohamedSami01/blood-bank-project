import React, { useEffect, useState, useContext } from 'react'
import api from '../services/api'
import { AuthContext } from '../context/AuthContext'

export default function Members(){
  const { user } = useContext(AuthContext)
  const [members, setMembers] = useState([])
  const [loading, setLoading] = useState(true)

  async function load(){
    setLoading(true)
    const res = await api.get('/members')
    setMembers(res.data)
    setLoading(false)
  }

  useEffect(()=>{ load() }, [])

  async function handleDelete(id){
    if(!confirm('Delete member?')) return
    await api.delete(`/members/${id}`)
    setMembers(m => m.filter(x => x._id !== id))
  }

  async function handleCheckin(id){
    await api.post('/attendance/checkin', { memberId: id })
    alert('Checked in')
  }

  async function handleGenerateQr(id){
    try{
      const res = await api.get(`/members/${id}/qr`)
      const url = res.data.data.url
      // open in new tab
      window.open(url, '_blank')
    }catch(err){
      alert(err.response?.data?.message || 'Failed to generate QR')
    }
  }

  return (
    <div style={{padding:20}}>
      <h3>Members</h3>
      {loading && <div>Loading...</div>}
      {!loading && (
        <table className="table">
          <thead><tr><th>#</th><th>Name</th><th>Email</th><th>Subscription</th><th>Actions</th></tr></thead>
          <tbody>
            {members.map((m, i)=> (
              <tr key={m._id}>
                <td>{i+1}</td>
                <td>{m.fullName}</td>
                <td>{m.email || '-'}</td>
                <td>{m.subscription ? m.subscription.name : '-'}</td>
                <td>
                  {(user && (user.role === 'admin' || user.role === 'trainer')) && (
                    <button className="btn btn-sm btn-success me-2" onClick={()=>handleCheckin(m._id)}>Check-in</button>
                  )}
                  {user && user.role === 'admin' && (
                    <>
                      <button className="btn btn-sm btn-secondary me-2" onClick={()=>handleGenerateQr(m._id)}>Generate QR</button>
                      <button className="btn btn-sm btn-danger" onClick={()=>handleDelete(m._id)}>Delete</button>
                    </>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  )
}
