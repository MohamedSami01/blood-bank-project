const Joi = require('joi');

const createMemberSchema = Joi.object({
  fullName: Joi.string().min(1).required(),
  email: Joi.string().email().optional().allow('', null),
  phone: Joi.string().optional().allow('', null),
  dob: Joi.date().optional().allow(null),
  subscription: Joi.string().optional().allow('', null)
});

const updateMemberSchema = Joi.object({
  fullName: Joi.string().min(1).optional(),
  email: Joi.string().email().optional().allow('', null),
  phone: Joi.string().optional().allow('', null),
  dob: Joi.date().optional().allow(null),
  subscription: Joi.string().optional().allow('', null)
});

module.exports = { createMemberSchema, updateMemberSchema };
