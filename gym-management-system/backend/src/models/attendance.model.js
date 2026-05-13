const mongoose = require('mongoose');

const AttendanceSchema = new mongoose.Schema({
  member: { type: mongoose.Schema.Types.ObjectId, ref: 'Member', required: true },
  checkIn: { type: Date, default: Date.now },
  source: { type: String, enum: ['manual','qr','api'], default: 'manual' },
  checkedInBy: { type: mongoose.Schema.Types.ObjectId, ref: 'User' }
 
});

module.exports = mongoose.model('Attendance', AttendanceSchema);
