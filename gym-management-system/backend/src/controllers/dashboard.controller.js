const dashboardService = require('../services/dashboard.service');

exports.stats = async (req, res, next) => {
  try{
    const data = await dashboardService.getStats();
    return res.json({ success: true, message: 'Dashboard stats', data });
  }catch(err){ return next(err) }
};

exports.revenueMonthly = async (req, res, next) => {
  try{
    const months = parseInt(req.query.months) || 12;
    const data = await dashboardService.getRevenueMonthly(months);
    return res.json({ success: true, message: 'Revenue monthly', data });
  }catch(err){ return next(err) }
};

exports.expiring = async (req, res, next) => {
  try{
    const nextDays = parseInt(req.query.nextDays) || 3;
    const data = await dashboardService.getExpiring(nextDays);
    return res.json({ success: true, message: 'Expiring members', data });
  }catch(err){ return next(err) }
};
