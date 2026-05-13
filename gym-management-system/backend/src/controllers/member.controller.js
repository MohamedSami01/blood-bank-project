const memberService = require('../services/member.service');

exports.list = async (req, res, next) => {
  try{
    const members = await memberService.listMembers();
    return res.json({ success: true, message: 'Members fetched', data: members });
  }catch(err){ return next(err) }
};

exports.get = async (req, res, next) => {
  try{
    const m = await memberService.getMember(req.params.id);
    if(!m){ const e = new Error('Member not found'); e.status = 404; return next(e); }
    return res.json({ success: true, message: 'Member fetched', data: m });
  }catch(err){ return next(err) }
};

exports.create = async (req, res, next) => {
  try{
    const m = await memberService.createMember(req.body);
    return res.status(201).json({ success: true, message: 'Member created', data: m });
  }catch(err){ return next(err) }
};

exports.update = async (req, res, next) => {
  try{
    const m = await memberService.updateMember(req.params.id, req.body);
    if(!m){ const e = new Error('Member not found'); e.status = 404; return next(e); }
    return res.json({ success: true, message: 'Member updated', data: m });
  }catch(err){ return next(err) }
};

exports.delete = async (req, res, next) => {
  try{
    const m = await memberService.deleteMember(req.params.id);
    if(!m){ const e = new Error('Member not found'); e.status = 404; return next(e); }
    return res.json({ success: true, message: 'Member deleted' });
  }catch(err){ return next(err) }
};

exports.updateSubscription = async (req, res, next) => {
  try{
    const { subscriptionId } = req.body;
    const m = await memberService.updateSubscription(req.params.id, subscriptionId);
    return res.json({ success: true, message: 'Subscription updated', data: m });
  }catch(err){ return next(err) }
};
