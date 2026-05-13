import React, { useEffect, useRef, useContext, useState } from 'react'
import { AuthContext } from '../context/AuthContext'
import api from '../services/api'

export default function QRScanner(){
  const { user } = useContext(AuthContext)
  const [message, setMessage] = useState(null)
  const readerRef = useRef(null)

  useEffect(()=>{
    if(!user) return
    // load script
    const script = document.createElement('script')
    script.src = 'https://unpkg.com/html5-qrcode@2.3.8/minified/html5-qrcode.min.js'
    script.async = true
    script.onload = () => startScanner()
    document.body.appendChild(script)

    return () => {
      if(window.html5QrcodeScanner){ try{ window.html5QrcodeScanner.stop().catch(()=>{}); }catch(e){} }
      document.body.removeChild(script)
    }
  }, [user])

  function startScanner(){
    if(!window.Html5Qrcode) { setMessage('Failed to load scanner'); return }
    const html5QrCode = new window.Html5Qrcode("qr-reader");
    window.html5QrcodeScanner = html5QrCode;
    const config = { fps: 10, qrbox: 250 };
    html5QrCode.start({ facingMode: "environment" }, config, onScanSuccess, onScanFailure).catch(err => setMessage('Scanner error'))
  }

  async function onScanSuccess(decodedText, decodedResult){
    // stop scanner
    try{ await window.html5QrcodeScanner.stop(); }catch(e){}
    setMessage('Scanned: ' + decodedText)
    // send to backend
    try{
      const res = await api.post('/attendance/checkin-qr', { qrData: decodedText })
      setMessage(res.data.message || 'Checked in')
    }catch(err){
      setMessage(err.response?.data?.message || 'Check-in failed')
    }
  }

  function onScanFailure(error){ /* ignore errors during scanning */ }

  if(!user) return <div style={{padding:20}}>Please login as Trainer or Admin to use scanner</div>

  return (
    <div style={{padding:20}}>
      <h3>QR Scanner</h3>
      <div id="qr-reader" style={{width:500}} />
      {message && <div style={{marginTop:12}}>{message}</div>}
    </div>
  )
}
