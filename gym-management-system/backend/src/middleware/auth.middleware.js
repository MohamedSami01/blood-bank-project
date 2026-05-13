const jwt = require('jsonwebtoken');
const JWT_SECRET = process.env.JWT_SECRET || 'dev-jwt-secret';

function verifyToken(req, res, next){
  const auth = req.headers['authorization'] || req.headers['Authorization'];
  if(!auth || !auth.startsWith('Bearer ')) return res.status(401).json({ error: 'No token provided' });
  const token = auth.split(' ')[1];
  try{
    const decoded = jwt.verify(token, JWT_SECRET);
    req.user = decoded;
    return next();
  }catch(err){
    return res.status(401).json({ error: 'Invalid token' });
  }
}

function authorizeRoles(...allowed){
  return (req, res, next) => {
    if(!req.user) return res.status(401).json({ error: 'Unauthorized' });
    if(allowed.includes(req.user.role)) return next();
    return res.status(403).json({ error: 'Forbidden' });
  };
}

module.exports = { verifyToken, authorizeRoles };
