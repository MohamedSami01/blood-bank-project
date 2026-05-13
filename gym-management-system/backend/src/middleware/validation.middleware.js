const Joi = require('joi');

function validateBody(schema){
  return (req, res, next) => {
    const { error, value } = schema.validate(req.body, { abortEarly: false, convert: true });
    if(error){
      const details = error.details.map(d => ({ message: d.message, path: d.path }));
      const err = new Error('Validation failed');
      err.name = 'ValidationError';
      err.details = details;
      err.status = 400;
      return next(err);
    }
    req.body = value;
    next();
  };
}

module.exports = { validateBody };
