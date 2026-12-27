# Agent Guidelines

A personal website built with Jekyll on the [al-folio](https://github.com/alshedivat/al-folio) theme. How the theme works is documented there.

## Local Development

```bash
# First time only; ImageMagick and Poppler are needed too
bundle install
npm install

# Serve the site at http://localhost:4000 and rebuild it after every change
bundle exec jekyll serve
```

## Before Every Commit

1. Format the code:

   ```bash
   npx prettier . --write
   ```

2. Build the site, then run the tests, which read `_site/`:

   ```bash
   bundle exec jekyll build
   for t in test/*_test.rb; do bundle exec ruby "$t"; done
   ```

3. Look at the changed pages: navigation, images and dark mode.

A push to `main` builds the site and publishes it.

## Critical Configuration

In `_config.yml`:

- `url: https://utsav-akhaury.github.io` goes with an empty `baseurl:`, because this is a personal site.
- Quote strings with special characters: `title: "My: Cool Site"`
