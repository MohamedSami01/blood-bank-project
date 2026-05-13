const backupService = require('../services/backup.service');
const User = require('../models/user.model');
const Member = require('../models/member.model');
const Payment = require('../models/payment.model');
const Attendance = require('../models/attendance.model');
const Subscription = require('../models/subscription.model');

exports.listBackups = async (req, res, next) => {
  try{
    const files = await backupService.listBackups();
    return res.json({ success: true, data: files });
  }catch(err){ next(err) }
};

exports.createBackup = async (req, res, next) => {
  try{
    const filepath = await backupService.runBackup();
    return res.json({ success: true, message: 'Backup created', data: { filepath } });
  }catch(err){ next(err) }
};

// restore expects a JSON body with collections arrays: users, members, payments, attendance, subscriptions
exports.restore = async (req, res, next) => {
  try{
    if(!req.body || typeof req.body !== 'object'){
      const e = new Error('Invalid restore payload'); e.status = 400; throw e;
    }
    const payload = req.body;

    // warning: destructive restore - replace collections
    if(payload.users){
      await User.deleteMany({});
      if(payload.users.length) await User.insertMany(payload.users);
    }
    if(payload.members){
      await Member.deleteMany({});
      if(payload.members.length) await Member.insertMany(payload.members);
    }
    if(payload.payments){
      await Payment.deleteMany({});
      if(payload.payments.length) await Payment.insertMany(payload.payments);
    }
    if(payload.attendance){
      await Attendance.deleteMany({});
      if(payload.attendance.length) await Attendance.insertMany(payload.attendance);
    }
    if(payload.subscriptions){
      await Subscription.deleteMany({});
      if(payload.subscriptions.length) await Subscription.insertMany(payload.subscriptions);
    }

    return res.json({ success: true, message: 'Restore completed' });
  }catch(err){ next(err) }
};
