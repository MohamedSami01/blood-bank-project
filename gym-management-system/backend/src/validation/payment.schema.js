const Joi = require('joi');

const createPaymentSchema = Joi.object({
  memberId: Joi.string().required(),
  amount: Joi.number().positive().required(),
  subscriptionId: Joi.string().optional().allow('', null),
  startDate: Joi.date().optional().allow(null)
});

module.exports = { createPaymentSchema };
