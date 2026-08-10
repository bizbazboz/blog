---
layout: post
title: "Setting up a federated Matrix Synapse server with Docker and Cloudflare Tunnel"
author: "BizBazBoz"
date: 2026-08-10T11:59:22 +0000
description: "Run a federated Matrix Synapse homeserver with Docker, PostgreSQL, Cloudflare Tunnel, and .well-known delegation without opening inbound ports."
keywords:
  - matrix
  - docker
  - cloudflare tunnel
  - federation
  - self-hosting
  - cloudflare functions
---


This guide shows how to run a Matrix Synapse homeserver in Docker, expose it through Cloudflare Tunnel, and make federation work using Matrix `.well-known` delegation.

The goal is:

- no public inbound ports on your server
- Synapse running in Docker
- Cloudflare Tunnel handling HTTPS
- federation working properly
- Matrix IDs like `@alice:example.com`
- Synapse reachable at `https://matrix.example.com`

This setup uses:

{% highlight text %}
example.com
{% endhighlight %}

as the Matrix server name, and:

{% highlight text %}
matrix.example.com
{% endhighlight %}

as the public Synapse hostname.

Replace those with your own domain.


Do not set the Synapse server name to `matrix.example.com` unless you want Matrix IDs like:

{% highlight text %}
@alice:matrix.example.com
{% endhighlight %}

That works, but it is less tidy.

---

## What you will need

You need:

- a domain managed through Cloudflare
- Docker and Docker Compose installed
- Cloudflare Tunnel already set up, or permission to create one
- a server capable of running Synapse and PostgreSQL
- shell access to the server
- a subdomain for Matrix, for example:

{% highlight text %}
matrix.example.com
{% endhighlight %}

You also need to decide how you will serve Matrix `.well-known` files from your root domain:

{% highlight text %}
https://example.com/.well-known/matrix/server
https://example.com/.well-known/matrix/client
{% endhighlight %}

There are two good options:

Option A:

Serve static `.well-known` files from your existing root website.

Use this if you control the existing website at `example.com`.

Option B:

Use a Cloudflare Worker for only the Matrix `.well-known` paths.

Use this if your root website is already hosted somewhere else and you do not want to touch it.

Both options are covered below.

---

## How Matrix federation will work

Matrix federation normally tries to reach your homeserver using your server name.

If your Matrix server name is:

{% highlight text %}
example.com
{% endhighlight %}

other Matrix servers need to know where to connect.

Instead of exposing port `8448`, this guide uses Matrix delegation.

You publish this file:

{% highlight text %}
https://example.com/.well-known/matrix/server
{% endhighlight %}

with this content:

{% highlight json %}
{
  "m.server": "matrix.example.com:443"
}
{% endhighlight %}

That tells other Matrix servers:

{% highlight text %}
Federate with example.com by connecting to matrix.example.com on port 443.
{% endhighlight %}

So your final layout is:

{% highlight text %}
Matrix IDs: @user:example.com
Synapse public URL: https://matrix.example.com
Federation target: matrix.example.com:443
Root well-known: https://example.com/.well-known/matrix/*
{% endhighlight %}

Cloudflare Tunnel handles the HTTPS connection to Synapse.

---

## 1. Create the Matrix folders

This guide stores Matrix config under:

{% highlight text %}
/srv/config/matrix
{% endhighlight %}

Create the folders:

{% highlight bash %}
sudo mkdir -p /srv/config/matrix/{synapse,postgres}
sudo chown -R "$USER:$USER" /srv/config/matrix
cd /srv/config/matrix
{% endhighlight %}

This creates:

{% highlight text %}
/srv/config/matrix/synapse
/srv/config/matrix/postgres
{% endhighlight %}

The `synapse` folder stores Synapse config, media, and signing keys.

The `postgres` folder stores the PostgreSQL database files.

---

## 2. Generate the Synapse config

Run:

{% highlight bash %}
docker run -it --rm \
  -v /srv/config/matrix/synapse:/data \
  -e SYNAPSE_SERVER_NAME=example.com \
  -e SYNAPSE_REPORT_STATS=no \
  matrixdotorg/synapse:latest generate
{% endhighlight %}


If Docker appears to hang while pulling the image, it is probably still downloading or extracting layers.

You can pull the image first:

{% highlight bash %}
docker pull matrixdotorg/synapse:latest
{% endhighlight %}

Then rerun the generate command.

After generation, you should have files like:

{% highlight text %}
/srv/config/matrix/synapse/homeserver.yaml
/srv/config/matrix/synapse/example.com.signing.key
{% endhighlight %}

The signing key is important. Back it up. If you lose it, your homeserver identity gets very annoying very quickly.

---

## 3. Edit `homeserver.yaml`

Open the config file:

{% highlight bash %}
nano /srv/config/matrix/synapse/homeserver.yaml
{% endhighlight %}

If nano says the file is unwritable, fix ownership temporarily:

{% highlight bash %}
sudo chown -R "$USER:$USER" /srv/config/matrix/synapse
{% endhighlight %}

Then reopen the file.

A newly generated Synapse config may look fairly small. That is normal.

You need these settings.

Set the server name:

{% highlight yaml %}
server_name: "example.com"
{% endhighlight %}

Add the public base URL:

{% highlight yaml %}
public_baseurl: "https://matrix.example.com/"
{% endhighlight %}


Make sure the listener looks like this:

{% highlight yaml %}
listeners:
  - port: 8008
    tls: false
    type: http
    x_forwarded: true
    bind_addresses: ['0.0.0.0']

    resources:
      - names: [client, federation]
        compress: false
{% endhighlight %}

Replace the default SQLite database section:

{% highlight yaml %}
database:
  name: sqlite3
  args:
    database: /data/homeserver.db
{% endhighlight %}

with PostgreSQL:

{% highlight yaml %}
database:
  name: psycopg2
  args:
    user: synapse
    password: CHANGE_ME_TO_A_LONG_RANDOM_PASSWORD
    database: synapse
    host: postgres
    cp_min: 5
    cp_max: 10
{% endhighlight %}

Disable public registration unless you deliberately want open signups:

{% highlight yaml %}
enable_registration: false
{% endhighlight %}

Keep the generated secret values and signing key path. Do not delete lines like these:

{% highlight yaml %}
registration_shared_secret: "..."
macaroon_secret_key: "..."
form_secret: "..."
signing_key_path: "/data/example.com.signing.key"
{% endhighlight %}

Do not post these secrets publicly.

The signing key is especially sensitive.

---

## 4. Create the Docker Compose file

Create:

{% highlight bash %}
nano /srv/config/matrix/docker-compose.yml
{% endhighlight %}

Use this:

{% highlight yaml %}
services:
  postgres:
    image: postgres:16-alpine
    container_name: matrix-postgres
    restart: unless-stopped
    environment:
      POSTGRES_DB: synapse
      POSTGRES_USER: synapse
      POSTGRES_PASSWORD: CHANGE_ME_TO_A_LONG_RANDOM_PASSWORD
      POSTGRES_INITDB_ARGS: "--encoding=UTF8 --locale=C"
    volumes:
      - /srv/config/matrix/postgres:/var/lib/postgresql/data
    networks:
      - matrix

  synapse:
    image: matrixdotorg/synapse:latest
    container_name: matrix-synapse
    restart: unless-stopped
    depends_on:
      - postgres
    volumes:
      - /srv/config/matrix/synapse:/data
    ports:
      - "127.0.0.1:8008:8008"
    networks:
      - matrix

networks:
  matrix:
    name: matrix
    driver: bridge
{% endhighlight %}

The important part is this:

{% highlight yaml %}
ports:
  - "127.0.0.1:8008:8008"
{% endhighlight %}

That exposes Synapse only on the host itself.

Do not use this unless you intentionally want Synapse exposed on your LAN/public interface:

{% highlight yaml %}
ports:
  - "8008:8008"
{% endhighlight %}

That is not needed when using Cloudflare Tunnel.

Also make sure the PostgreSQL password matches in both files:

{% highlight text %}
/srv/config/matrix/docker-compose.yml
/srv/config/matrix/synapse/homeserver.yaml
{% endhighlight %}

---

## 5. Start Synapse and PostgreSQL

Run:

{% highlight bash %}
cd /srv/config/matrix
docker compose up -d
{% endhighlight %}

Check the containers:

{% highlight bash %}
docker compose ps
{% endhighlight %}

Check Synapse logs:

{% highlight bash %}
docker compose logs -f synapse
{% endhighlight %}

If Synapse complains about permissions on the signing key, run:

{% highlight bash %}
sudo chown -R 991:991 /srv/config/matrix/synapse
sudo chmod 600 /srv/config/matrix/synapse/*.signing.key
sudo chmod 644 /srv/config/matrix/synapse/homeserver.yaml
{% endhighlight %}

Then restart Synapse:

{% highlight bash %}
cd /srv/config/matrix
docker compose restart synapse
{% endhighlight %}

Check logs again:

{% highlight bash %}
docker compose logs -f synapse
{% endhighlight %}

The official Synapse container commonly runs as UID/GID `991`, so this gives the container access to its config and signing key.

If you need to edit the config again later, either use:

{% highlight bash %}
sudo nano /srv/config/matrix/synapse/homeserver.yaml
{% endhighlight %}

or temporarily change ownership back to your user, edit it, then return ownership to `991:991`.

---

## 6. Test Synapse locally

Once the container is running, test the local Synapse endpoint:

{% highlight bash %}
curl -i http://127.0.0.1:8008/_matrix/client/versions
{% endhighlight %}

You should get a JSON response.

Also test the federation endpoint locally through the published localhost port:

{% highlight bash %}
curl -i http://127.0.0.1:8008/_matrix/federation/v1/version
{% endhighlight %}

Expected response should include something like:

{% highlight json %}
{
  "server": {
    "name": "Synapse",
    "version": "..."
  }
}
{% endhighlight %}

---

## 7. Configure Cloudflare Tunnel

This guide assumes `cloudflared` is running on the host, not inside Docker.

The tunnel path is:

{% highlight text %}
Internet
  -> Cloudflare
  -> cloudflared on the host
  -> http://127.0.0.1:8008
  -> Synapse container
{% endhighlight %}

Find your Cloudflare Tunnel config.

Common locations:

{% highlight text %}
/etc/cloudflared/config.yml
~/.cloudflared/config.yml
/srv/config/cloudflared/config.yml
{% endhighlight %}

If using systemd, `/etc/cloudflared/config.yml` is common.

Edit it:

{% highlight bash %}
sudo nano /etc/cloudflared/config.yml
{% endhighlight %}

Add an ingress rule for Matrix:

{% highlight yaml %}
ingress:
  - hostname: matrix.example.com
    service: http://127.0.0.1:8008

  - service: http_status:404
{% endhighlight %}

If you already have other ingress rules, insert this above the final catch-all rule:

{% highlight yaml %}
  - hostname: matrix.example.com
    service: http://127.0.0.1:8008
{% endhighlight %}


Restart cloudflared:

{% highlight bash %}
sudo systemctl restart cloudflared
{% endhighlight %}

Check status:

{% highlight bash %}
systemctl status cloudflared --no-pager
{% endhighlight %}

Check logs:

{% highlight bash %}
journalctl -u cloudflared -f
{% endhighlight %}

If you need to create the DNS route:

{% highlight bash %}
cloudflared tunnel route dns YOUR_TUNNEL_NAME matrix.example.com
{% endhighlight %}

Example:

{% highlight bash %}
cloudflared tunnel route dns matrix matrix.example.com
{% endhighlight %}

Or create the route in the Cloudflare dashboard.

---

## 8. Test the public Matrix endpoint

Run:

{% highlight bash %}
curl -i https://matrix.example.com/_matrix/client/versions
{% endhighlight %}

You should get:

{% highlight text %}
HTTP/2 200
content-type: application/json
{% endhighlight %}

Then test federation:

{% highlight bash %}
curl -i https://matrix.example.com/_matrix/federation/v1/version
{% endhighlight %}

You should get a JSON response from Synapse.

If this works, Cloudflare Tunnel is routing to Synapse correctly.

---

## 9. Set up Matrix `.well-known`

You now need the root domain to tell Matrix clients and other Matrix servers where your homeserver lives.

These URLs need to work:

{% highlight text %}
https://example.com/.well-known/matrix/server
https://example.com/.well-known/matrix/client
{% endhighlight %}

The server file is required for clean federation.

The client file helps Matrix clients discover the homeserver automatically.

You have two options.

---

# Option A: Serve `.well-known` from your existing root website

Use this if you already control the website at:

{% highlight text %}
https://example.com
{% endhighlight %}

Create this file on your existing website:

{% highlight text %}
/.well-known/matrix/server
{% endhighlight %}

Content:

{% highlight json %}
{
  "m.server": "matrix.example.com:443"
}
{% endhighlight %}

Create this file too:

{% highlight text %}
/.well-known/matrix/client
{% endhighlight %}

Content:

{% highlight json %}
{
  "m.homeserver": {
    "base_url": "https://matrix.example.com"
  }
}
{% endhighlight %}

Make sure both return:

{% highlight text %}
Content-Type: application/json
Access-Control-Allow-Origin: *
{% endhighlight %}

If your existing root site is nginx, an example config could be:

{% highlight nginx %}
location = /.well-known/matrix/server {
    default_type application/json;
    add_header Access-Control-Allow-Origin * always;
    return 200 '{"m.server":"matrix.example.com:443"}';
}

location = /.well-known/matrix/client {
    default_type application/json;
    add_header Access-Control-Allow-Origin * always;
    return 200 '{"m.homeserver":{"base_url":"https://matrix.example.com"}}';
}
{% endhighlight %}


Then reload nginx:

{% highlight bash %}
sudo nginx -t
sudo systemctl reload nginx
{% endhighlight %}

If your root site is Caddy, you can use:

{% highlight text %}
example.com {
    handle /.well-known/matrix/server {
        header Content-Type application/json
        header Access-Control-Allow-Origin *
        respond `{"m.server":"matrix.example.com:443"}`
    }

    handle /.well-known/matrix/client {
        header Content-Type application/json
        header Access-Control-Allow-Origin *
        respond `{"m.homeserver":{"base_url":"https://matrix.example.com"}}`
    }

    # your existing site config below
}
{% endhighlight %}

If your site is static, create files at:

{% highlight text %}
public/.well-known/matrix/server
public/.well-known/matrix/client
{% endhighlight %}

or wherever your web root is.

---

# Option B: Use a Cloudflare Worker for `.well-known`

Use this if your root domain is already hosted somewhere else and you do not want to modify that site.

Cloudflare does not have a simple DNS-level “well-known folder” feature.

A Worker is the clean way to intercept only:

{% highlight text %}
example.com/.well-known/matrix/*
{% endhighlight %}

while leaving the rest of your root website alone.

Create a Cloudflare Worker with this code:

{% highlight javascript %}
export default {
  async fetch(request) {
    const url = new URL(request.url);

    if (url.pathname === "/.well-known/matrix/server") {
      return new Response(
        JSON.stringify({
          "m.server": "matrix.example.com:443"
        }),
        {
          headers: {
            "content-type": "application/json",
            "access-control-allow-origin": "*"
          }
        }
      );
    }

    if (url.pathname === "/.well-known/matrix/client") {
      return new Response(
        JSON.stringify({
          "m.homeserver": {
            "base_url": "https://matrix.example.com"
          }
        }),
        {
          headers: {
            "content-type": "application/json",
            "access-control-allow-origin": "*"
          }
        }
      );
    }

    return fetch(request);
  }
}
{% endhighlight %}

Then add a Worker route:

{% highlight text %}
example.com/.well-known/matrix/*
{% endhighlight %}


This lets the Worker answer only the Matrix discovery paths. Everything else on your root domain keeps going to the existing website.

Double-check every hostname in the `.well-known` responses. A one-letter typo is enough to break federation; computers remain joyless about this.


---

## 10. Verify `.well-known`

Check the federation discovery file:

{% highlight bash %}
curl -i https://example.com/.well-known/matrix/server
{% endhighlight %}

Expected body:

{% highlight json %}
{
  "m.server": "matrix.example.com:443"
}
{% endhighlight %}

Check the client discovery file:

{% highlight bash %}
curl -i https://example.com/.well-known/matrix/client
{% endhighlight %}

Expected body:

{% highlight json %}
{
  "m.homeserver": {
    "base_url": "https://matrix.example.com"
  }
}
{% endhighlight %}


---

## 11. Create your first admin user

Run:

{% highlight bash %}
docker exec -it matrix-synapse register_new_matrix_user \
  -c /data/homeserver.yaml \
  http://localhost:8008
{% endhighlight %}

When prompted:

{% highlight text %}
New user localpart [root]:
{% endhighlight %}

Enter a username, for example:

{% highlight text %}
admin
{% endhighlight %}

Then enter a strong password.

When asked:

{% highlight text %}
Make admin [no]:
{% endhighlight %}

type:

{% highlight text %}
yes
{% endhighlight %}

Your Matrix ID will be:

{% highlight text %}
@admin:example.com
{% endhighlight %}


---

## 12. Log in with a Matrix client

Use Element or another Matrix client.

Homeserver URL:

{% highlight text %}
https://matrix.example.com
{% endhighlight %}


Log in with the user you created.

---

## 13. Test federation

Use the Matrix Federation Tester:

{% highlight text %}
https://federationtester.matrix.org/
{% endhighlight %}

Enter your server name, not your Matrix subdomain.

Correct:

{% highlight text %}
example.com
{% endhighlight %}


Incorrect, unless you deliberately used this as your Synapse server name:

{% highlight text %}
matrix.example.com
{% endhighlight %}

The tester should discover:

{% highlight text %}
example.com
  -> .well-known
  -> matrix.example.com:443
{% endhighlight %}

If it reports zero connection results, check your `.well-known` response first.

Run:

{% highlight bash %}
curl -i https://example.com/.well-known/matrix/server
{% endhighlight %}

Make sure the hostname is exactly right.

---

## 14. Cloudflare settings

For Matrix to work properly, avoid putting browser-only protection in front of Matrix endpoints.

Do not enable Cloudflare Access for:

{% highlight text %}
matrix.example.com
{% endhighlight %}

Avoid challenges or restrictive WAF rules on:

{% highlight text %}
/_matrix/client/*
/_matrix/federation/*
/.well-known/matrix/*
{% endhighlight %}

Matrix servers are not browsers. If Cloudflare asks another homeserver to solve a JavaScript challenge, federation will fail.

Recommended Cloudflare settings:

{% highlight text %}
SSL/TLS mode: Full or Full strict
Cloudflare Access: disabled for Matrix
Bot challenges: disabled for Matrix paths
Caching: do not cache Matrix API responses aggressively
Rocket Loader: not relevant, best left away from Matrix
{% endhighlight %}

---

## 15. Backups

Back up:

{% highlight text %}
/srv/config/matrix/synapse
/srv/config/matrix/postgres
/srv/config/matrix/docker-compose.yml
{% endhighlight %}

Especially back up the signing key:

{% highlight text %}
/srv/config/matrix/synapse/example.com.signing.key
{% endhighlight %}

or for your real domain:

{% highlight text %}
/srv/config/matrix/synapse/YOUR_DOMAIN.signing.key
{% endhighlight %}

A simple PostgreSQL dump:

{% highlight bash %}
docker exec matrix-postgres pg_dump -U synapse synapse > /srv/config/matrix/synapse-db-$(date +%F).sql
{% endhighlight %}

A cold backup:

{% highlight bash %}
cd /srv/config/matrix
docker compose down
sudo tar -czf /srv/config/matrix-backup-$(date +%F).tar.gz /srv/config/matrix
docker compose up -d
{% endhighlight %}

Do not skip backups. Matrix media and database state are not things you want to lovingly reconstruct by hand.

---

## 16. Updating Synapse

Update the containers:

{% highlight bash %}
cd /srv/config/matrix
docker compose pull
docker compose up -d
docker compose logs -f synapse
{% endhighlight %}

For a more controlled setup, pin Synapse to a specific version instead of using `latest`:

{% highlight yaml %}
image: matrixdotorg/synapse:v1.156.0
{% endhighlight %}

Using `latest` is convenient. Pinning versions is calmer.

---

