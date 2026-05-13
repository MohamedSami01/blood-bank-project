const attendanceService = require('../services/attendance.service');

exports.checkin = async (req, res, next) => {
  try{
    const memberId = req.body.memberId || req.params.memberId;
    if(!memberId){ const e = new Error('memberId is required'); e.status = 400; return next(e); }
    const checkedInBy = req.user && req.user.id;
    const record = await attendanceService.markAttendance({ memberId, checkedInBy, source: req.body.source || 'manual' });
    return res.status(201).json({ success: true, message: 'Attendance recorded', data: record });
  }catch(err){ return next(err) }
};

exports.checkinQr = async (req, res, next) => {
  try{
    let qrData = req.body.qrData || req.body.memberId;
    if(!qrData){ const e = new Error('qrData is required'); e.status = 400; return next(e); }
    // qrData is expected to be the memberId string
    const memberId = String(qrData).trim();
    const mongoose = require('mongoose');
    if(!mongoose.Types.ObjectId.isValid(memberId)){ const e = new Error('Invalid memberId in QR'); e.status = 400; return next(e); }
    const checkedInBy = req.user && req.user.id;
    const record = await attendanceService.markAttendance({ memberId, checkedInBy, source: 'qr' });
    return res.status(201).json({ success: true, message: 'Attendance recorded via QR', data: record });
  }catch(err){ return next(err) }
};
