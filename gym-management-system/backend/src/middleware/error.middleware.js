const mongoose = require('mongoose');

function errorHandler(err, req, res, next){
  // Default
  const status = err.status || 500;
  let message = err.message || 'Server Error';
  let data = null;

  // Joi validation
  if(err.name === 'ValidationError' && err.details){
    data = { details: err.details };
    return res.status(400).json({ success:false, message: message, data });
  }

  // Mongoose validation
  if(err instanceof mongoose.Error.ValidationError){
    const details = Object.values(err.errors).map(e => e.message);
    return res.status(400).json({ success:false, message: 'Database validation error', data: { details } });
  }

  // Duplicate key
  if(err.code && err.code === 11000){
    return res.status(409).json({ success:false, message: 'Duplicate key error', data: { keyValue: err.keyValue } });
  }

  // JWT errors
  if(err.name === 'JsonWebTokenError' || err.name === 'TokenExpiredError'){
    return res.status(401).json({ success:false, message: 'Authentication error', data: { name: err.name } });
  }

  // default
  return res.status(status).json({ success:false, message, data: err.data || null });
}

module.exports = { errorHandler };
