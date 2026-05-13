import React, { useContext, useState } from 'react'
import { AuthContext } from '../context/AuthContext'
import api from '../services/api'

export default function Payments(){
  const { user } = useContext(AuthContext)
  const [memberId, setMemberId] = useState('')
  const [amount, setAmount] = useState('')
  const [subscriptionId, setSubscriptionId] = useState('')
  const [receiptUrl, setReceiptUrl] = useState(null)

  if(!user || user.role !== 'admin') return <div style={{padding:20}}>Not authorized</div>

  const submit = async (e) =>{
    e.preventDefault()
    const res = await api.post('/payments', { memberId, amount: Number(amount), subscriptionId })
    setReceiptUrl(res.data.receiptUrl)
    alert('Payment recorded')
  }

  return (
    <div style={{padding:20}}>
      <h3>Payments (Admin)</h3>
      <form onSubmit={submit} style={{maxWidth:560}}>
        <div className="mb-2">
          <label>Member ID</label>
          <input className="form-control" value={memberId} onChange={e=>setMemberId(e.target.value)} />
        </div>
        <div className="mb-2">
          <label>Amount</label>
          <input className="form-control" value={amount} onChange={e=>setAmount(e.target.value)} />
        </div>
        <div className="mb-2">
          <label>Subscription ID (optional)</label>
          <input className="form-control" value={subscriptionId} onChange={e=>setSubscriptionId(e.target.value)} />
        </div>
        <button className="btn btn-primary">Create Payment & Generate Receipt</button>
      </form>

      {receiptUrl && (
        <div style={{marginTop:12}}>
          <a href={receiptUrl} target="_blank" rel="noreferrer">Download Receipt</a>
        </div>
      )}
    </div>
  )
}
