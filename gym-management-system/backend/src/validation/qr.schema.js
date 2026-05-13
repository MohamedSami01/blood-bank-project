const Joi = require('joi');

const qrCheckinSchema = Joi.object({
  qrData: Joi.string().required()
});

module.exports = { qrCheckinSchema };
