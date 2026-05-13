const mongoose = require('mongoose');

const GymSchema = new mongoose.Schema({
  name: { type: String, required: true },
  email: { type: String },
  plan: { type: String },
  createdAt: { type: Date, default: Date.now }
});

module.exports = mongoose.model('Gym', GymSchema);
