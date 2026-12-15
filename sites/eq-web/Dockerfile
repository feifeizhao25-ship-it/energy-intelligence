FROM caddy:2-alpine
COPY sites/eq-web/Caddyfile /etc/caddy/Caddyfile
COPY sites/eq-web/public/ /usr/share/caddy/
RUN find /usr/share/caddy -name '*.html' -exec sed -i 's|</head>|<script src="/ga.js" defer></script></head>|g' {} +
EXPOSE 8080
