const mongoose = require('mongoose');

const MemberSchema = new mongoose.Schema({
  fullName: { type: String, required: true },
  email: { type: String, unique: true, sparse: true },
  phone: { type: String },
  dob: { type: Date },
  joinDate: { type: Date, default: Date.now },
  subscription: { type: mongoose.Schema.Types.ObjectId, ref: 'Subscription' },
  subscriptionExpiry: { type: Date },
  qrCode: { type: String },
  active: { type: Boolean, default: true },
  createdAt: { type: Date, default: Date.now }
});

module.exports = mongoose.model('Member', MemberSchema);
