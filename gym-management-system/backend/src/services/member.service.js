const Member = require('../models/member.model');
const Subscription = require('../models/subscription.model');

async function listMembers(filter = {}){
  return Member.find(filter).populate('subscription').sort({ createdAt: -1 }).exec();
}

async function getMember(id){
  return Member.findById(id).populate('subscription').exec();
}

async function createMember(data){
  const m = new Member(data);
  return m.save();
}

async function updateMember(id, data){
  return Member.findByIdAndUpdate(id, data, { new: true }).exec();
}

async function deleteMember(id){
  return Member.findByIdAndDelete(id).exec();
}

async function updateSubscription(id, subscriptionId){
  // verify subscription exists
  const sub = await Subscription.findById(subscriptionId);
  if(!sub) throw new Error('Subscription not found');
  return Member.findByIdAndUpdate(id, { subscription: subscriptionId }, { new: true }).exec();
}

module.exports = { listMembers, getMember, createMember, updateMember, deleteMember, updateSubscription };
