FROM node:18-slim

WORKDIR /usr/src/app

# Install production dependencies
COPY package*.json ./
RUN npm ci --only=production

# Copy app source
COPY . .

# Add wait-for script
COPY wait-for.sh /usr/local/bin/wait-for.sh
RUN chmod +x /usr/local/bin/wait-for.sh

EXPOSE 5000

# Wait for mongo and then run the app
CMD ["/usr/local/bin/wait-for.sh", "mongo", "27017", "npm", "run", "start"]
FROM node:20-alpine
WORKDIR /usr/src/app
COPY package*.json ./
RUN npm ci --only=production
COPY . .
EXPOSE 5000
CMD [ "node", "src/app.js" ]
