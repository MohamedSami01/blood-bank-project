const bcrypt = require('bcryptjs');
const jwt = require('jsonwebtoken');
const User = require('../models/user.model');

const JWT_SECRET = process.env.JWT_SECRET || 'dev-jwt-secret';
const JWT_EXPIRES_IN = process.env.JWT_EXPIRES_IN || '7d';

async function registerUser({ name, email, password, role='trainer' }){
  const existing = await User.findOne({ email });
  if(existing) throw new Error('User already exists');
  const salt = await bcrypt.genSalt(10);
  const hash = await bcrypt.hash(password, salt);
  const user = new User({ name, email, password: hash, role });
  await user.save();
  return user;
}

async function validateUser(email, password){
  const user = await User.findOne({ email });
  if(!user) return null;
  const ok = await bcrypt.compare(password, user.password);
  if(!ok) return null;
  return user;
}

function generateToken(user){
  const payload = { id: user._id, email: user.email, role: user.role };
  return jwt.sign(payload, JWT_SECRET, { expiresIn: JWT_EXPIRES_IN });
}

module.exports = { registerUser, validateUser, generateToken };
