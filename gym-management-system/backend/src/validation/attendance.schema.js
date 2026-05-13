const Joi = require('joi');

const checkinSchema = Joi.object({
  memberId: Joi.string().required(),
  source: Joi.string().valid('manual','qr','api').optional().allow('', null)
});

module.exports = { checkinSchema };
