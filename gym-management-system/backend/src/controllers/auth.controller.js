const authService = require('../services/auth.service');
const User = require('../models/user.model');

exports.register = async (req, res) => {
  try{
    // only admins should call this endpoint; middleware will enforce role
    const { name, email, password, role } = req.body;
    const user = await authService.registerUser({ name, email, password, role });
    return res.status(201).json({ success: true, message: 'User created', data: { id: user._id, email: user.email, role: user.role } });
  }catch(err){
    return next(err);
  }
};

exports.login = async (req, res) => {
  try{
    const { email, password } = req.body;
    const user = await authService.validateUser(email, password);
    if(!user){ const e = new Error('Invalid credentials'); e.status = 401; return next(e); }
    const token = authService.generateToken(user);
    return res.json({ success: true, message: 'Login successful', data: { token, user: { id: user._id, email: user.email, name: user.name, role: user.role } } });
  }catch(err){
    return next(err);
  }
};

exports.me = async (req, res) => {
  try{
    const user = await User.findById(req.user.id).select('-password');
    return res.json({ success: true, message: 'Current user', data: user });
  }catch(err){
    return next(err);
  }
};
