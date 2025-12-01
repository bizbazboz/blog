# Jekyll on Cloudflare Pages

This repository was bootstrapped by following the [Cloudflare Pages Jekyll guide](https://developers.cloudflare.com/pages/framework-guides/deploy-a-jekyll-site/). It contains a stock Jekyll site using the `minima` theme and is ready to deploy to Cloudflare Pages.

## Prerequisites

- Ruby 3.x and Bundler (Bundler installs automatically when you run `jekyll new`, but you can also `gem install bundler`.)
- Jekyll CLI (`gem install jekyll`)
- Node.js is **not** required for a default Jekyll install, but Cloudflare Pages will provision it automatically.

## Install dependencies

```bash
bundle install
```

The gems listed in `Gemfile` will be installed locally into `vendor/bundle` (default Bundler behavior inside the container).

## Local development

```bash
bundle exec jekyll serve --livereload
```

- Serves the site at `http://127.0.0.1:4000`.
- Rebuilds when you edit content. Use `Ctrl+C` to stop the server.

## Production build

```bash
JEKYLL_ENV=production bundle exec jekyll build
```

- Outputs the static site into `_site/`.
- Cloudflare Pages runs the same command during deployment (see next section).

## Deploying to Cloudflare Pages

When creating a new Pages project:

- **Production branch:** `main`
- **Build command:** `bundle exec jekyll build`
- **Build output directory:** `_site`
- **Environment variables:** set `JEKYLL_ENV=production` (recommended)

Cloudflare will automatically install the dependencies from `Gemfile` using Bundler before running the build command. After the first deployment you can configure preview deployments the same way (they will run on every PR/branch).

## Customization

- Edit `_config.yml` to change site metadata (title, description, URLs).
- Add posts under `_posts/` using the `YYYY-MM-DD-title.md` naming convention.
- Create new pages such as `about.markdown` at the repository root and front-matter `layout: page`.
- Assets and SCSS live in `assets/`. The default stylesheet imports the Minima Sass partials.

## Useful commands

| Purpose | Command |
| --- | --- |
| Clean build artifacts | `bundle exec jekyll clean` |
| Build without serving | `bundle exec jekyll build` |
| Serve locally | `bundle exec jekyll serve --livereload` |

---

Feel free to extend the theme, add plugins in the `Gemfile`, or wire up GitHub Actions for additional validation before pushing to Cloudflare Pages.
