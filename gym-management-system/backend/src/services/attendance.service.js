const Attendance = require('../models/attendance.model');
const Member = require('../models/member.model');
const auditService = require('./audit.service');

async function markAttendance({ memberId, checkedInBy, source='manual' }){
  // ensure member exists
  const member = await Member.findById(memberId);
  if(!member) {
    const e = new Error('Member not found'); e.status = 404; throw e;
  }

  // prevent check-in if subscriptionExpired
  if(member.subscriptionExpiry){
    const now = new Date();
    if(member.subscriptionExpiry < now){
      const e = new Error('Subscription expired. Check-in denied'); e.status = 403; throw e;
    }
  }

  // prevent duplicate attendance for same day
  const startOfDay = new Date();
  startOfDay.setHours(0,0,0,0);
  const endOfDay = new Date();
  endOfDay.setHours(23,59,59,999);
  const existing = await Attendance.findOne({ member: memberId, checkIn: { $gte: startOfDay, $lte: endOfDay } });
  if(existing){
    const e = new Error('Member already checked in today'); e.status = 409; throw e;
  }

  const a = new Attendance({ member: memberId, checkedInBy, source });
  const saved = await a.save();

  // audit log
  try{ await auditService.createLog({ actor: checkedInBy, action: 'attendance.create', resourceType: 'Attendance', resourceId: saved._id, data: { member: memberId, source } }); }catch(_){}

  return saved;
}

module.exports = { markAttendance };
