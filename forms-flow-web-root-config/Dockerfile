# Base image
FROM node:24.21.0-alpine as build-stage

# Set working directory
WORKDIR /forms-flow-web-root-config/app

# Set build arguments
ARG NODE_ENV
ARG MF_FORMSFLOW_WEB_URL
ARG MF_FORMSFLOW_NAV_URL
ARG MF_FORMSFLOW_SERVICE_URL
ARG MF_FORMSFLOW_COMPONENTS_URL
ARG MF_FORMSFLOW_ADMIN_URL
ARG MF_FORMSFLOW_REVIEW_URL
ARG MF_FORMSFLOW_SUBMISSIONS_URL


# Set environment variables
ENV MF_FORMSFLOW_WEB_URL ${MF_FORMSFLOW_WEB_URL}
ENV MF_FORMSFLOW_NAV_URL ${MF_FORMSFLOW_NAV_URL}
ENV MF_FORMSFLOW_SERVICE_URL ${MF_FORMSFLOW_SERVICE_URL}
ENV MF_FORMSFLOW_COMPONENTS_URL ${MF_FORMSFLOW_COMPONENTS_URL}
ENV MF_FORMSFLOW_ADMIN_URL ${MF_FORMSFLOW_ADMIN_URL}
ENV MF_FORMSFLOW_REVIEW_URL ${MF_FORMSFLOW_REVIEW_URL}
ENV MF_FORMSFLOW_SUBMISSIONS_URL ${MF_FORMSFLOW_SUBMISSIONS_URL}
ENV NODE_ENV ${NODE_ENV}

# Add `/app/node_modules/.bin` to $PATH
ENV PATH /forms-flow-web-root-config/app/node_modules/.bin:$PATH

# Install necessary packages
RUN apk update && apk upgrade && \
    apk add --no-cache bash git openssh

# Install and cache app dependencies
COPY package-lock.json /forms-flow-web-root-config/app/package-lock.json
COPY package.json /forms-flow-web-root-config/app/package.json
COPY env.sh /forms-flow-web-root-config/app/env.sh
RUN npm ci --omit=dev

# Copy source code
COPY . /forms-flow-web-root-config/app/

# Build the application
RUN if [ $NODE_ENV == "development" ]; then \
        npm run build-dev:webpack; \
    else \
        npm run build:webpack; \
    fi


# Production stage
FROM nginx:1.30-alpine as production-stage

# Set label for image
LABEL Name="formsflow"

# Create directories
RUN mkdir /app
WORKDIR /usr/share/nginx/html/config

# Copy built files from build stage
COPY --from=build-stage /forms-flow-web-root-config/app/dist /usr/share/nginx/html
COPY --from=build-stage /forms-flow-web-root-config/app/env.sh /usr/share/nginx/html/config

# Copy nginx configuration
COPY nginx.conf /etc/nginx/nginx.conf

# Expose port
EXPOSE 8080

# Apply latest Alpine security patches and install necessary packages
RUN apk upgrade --no-cache && apk add --no-cache bash

# Set execute permission for env.sh
RUN chmod +x /usr/share/nginx/html/config/env.sh

# Run as the unprivileged nginx user (uid 101). nginx.conf listens on 8080 and
# keeps its pid/temp files in /tmp; env.sh rewrites config.js at startup.
RUN chown -R nginx:0 /usr/share/nginx/html/config /var/cache/nginx \
    && chmod -R g=u /usr/share/nginx/html/config /var/cache/nginx
USER 101

# Start Nginx server with environment setup
CMD ["/bin/bash", "-c", "nginx -g \"daemon off;\""]
# CMD ["/bin/bash", "-c", "/usr/share/nginx/html/config/env.sh && nginx -g \"daemon off;\""]
