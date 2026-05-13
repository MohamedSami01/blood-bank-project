const fs = require('fs');
const path = require('path');
const User = require('../models/user.model');
const Member = require('../models/member.model');
const Payment = require('../models/payment.model');
const Attendance = require('../models/attendance.model');
const Subscription = require('../models/subscription.model');

const BACKUP_DIR = path.join(__dirname, '..', '..', 'backups');
if(!fs.existsSync(BACKUP_DIR)) fs.mkdirSync(BACKUP_DIR, { recursive: true });

async function runBackup(){
  const date = new Date();
  const filename = `backup_${date.toISOString().slice(0,10)}_${Date.now()}.json`;
  const filepath = path.join(BACKUP_DIR, filename);
  const payload = {};
  payload.users = await User.find().lean().exec();
  payload.members = await Member.find().lean().exec();
  payload.payments = await Payment.find().lean().exec();
  payload.attendance = await Attendance.find().lean().exec();
  payload.subscriptions = await Subscription.find().lean().exec();

  fs.writeFileSync(filepath, JSON.stringify(payload, null, 2), 'utf8');
  return filepath;
}

async function listBackups(){
  return fs.readdirSync(BACKUP_DIR).filter(f => f.endsWith('.json')).sort();
}

function readBackupFile(filename){
  const filepath = path.join(BACKUP_DIR, filename);
  if(!fs.existsSync(filepath)) throw new Error('Backup not found');
  const content = fs.readFileSync(filepath, 'utf8');
  return JSON.parse(content);
}

module.exports = { runBackup, listBackups, readBackupFile };
