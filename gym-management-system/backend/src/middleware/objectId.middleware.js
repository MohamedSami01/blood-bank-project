const mongoose = require('mongoose');

function isValidObjectId(id){
  return mongoose.Types.ObjectId.isValid(String(id));
}

function validateParamId(paramName = 'id'){
  return (req, res, next) => {
    const val = req.params[paramName];
    if(!val || !isValidObjectId(val)){
      return res.status(400).json({ success:false, message: `Invalid ObjectId for param ${paramName}`, data: null });
    }
    next();
  };
}

function validateBodyObjectId(fieldName = 'memberId'){
  return (req, res, next) => {
    const val = req.body && req.body[fieldName];
    if(!val || !isValidObjectId(val)){
      return res.status(400).json({ success:false, message: `Invalid ObjectId for body field ${fieldName}`, data: null });
    }
    next();
  };
}

module.exports = { validateParamId, validateBodyObjectId };
