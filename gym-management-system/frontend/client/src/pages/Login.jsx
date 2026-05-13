import React, { useState, useContext } from 'react'
import { AuthContext } from '../context/AuthContext'
import { useNavigate } from 'react-router-dom'

export default function Login(){
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState(null)
  const { login } = useContext(AuthContext)
  const navigate = useNavigate()

  const submit = async (e) =>{
    e.preventDefault()
    try{
      await login(email, password)
      navigate('/')
    }catch(err){
      setError(err.response?.data?.error || 'Login failed')
    }
  }

  return (
    <div style={{maxWidth:480, margin:'40px auto', padding:20, border:'1px solid #ddd'}}>
      <h3>Login</h3>
      {error && <div style={{color:'red'}}>{error}</div>}
      <form onSubmit={submit}>
        <div style={{marginBottom:8}}>
          <label>Email</label>
          <input value={email} onChange={e=>setEmail(e.target.value)} className="form-control" />
        </div>
        <div style={{marginBottom:8}}>
          <label>Password</label>
          <input type="password" value={password} onChange={e=>setPassword(e.target.value)} className="form-control" />
        </div>
        <button className="btn btn-primary">Login</button>
      </form>
    </div>
  )
}
