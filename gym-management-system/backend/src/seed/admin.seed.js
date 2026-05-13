/**
 * Run this script to ensure an initial admin user exists.
 * Usage: NODE_ENV=development node src/seed/admin.seed.js
 */
const { connectDB } = require('../config/db');
const User = require('../models/user.model');
const bcrypt = require('bcryptjs');

async function createAdmin(){
  await connectDB();
  const email = process.env.ADMIN_EMAIL || 'admin@example.com';
  const password = process.env.ADMIN_PASSWORD || 'Admin@123';
  let admin = await User.findOne({ email });
  if(admin){
    console.log('Admin user exists:', email);
    process.exit(0);
  }
  const hash = await bcrypt.hash(password, 10);
  admin = new User({ name: 'Administrator', email, password: hash, role: 'admin' });
  await admin.save();
  console.log('Admin user created:', email, 'password:', password);
  process.exit(0);
}

createAdmin().catch(err => { console.error(err); process.exit(1); });
