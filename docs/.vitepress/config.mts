import { defineConfig } from 'vitepress'

// GitHub Pages serves from /playwright-utils-python/.
// Local dev overrides with DOCS_BASE=/ via `npm --prefix docs run dev`.
const base = process.env.DOCS_BASE || '/playwright-utils-python/'

export default defineConfig({
  title: 'Playwright Utils Python',
  description: 'API end-to-end test utilities for Playwright Python and pytest',

  base,
  lastUpdated: true,

  head: [
    ['link', { rel: 'icon', type: 'image/svg+xml', href: `${base}logo.svg` }]
  ],

  themeConfig: {
    logo: '/logo.svg',

    nav: [
      { text: 'Home', link: '/' },
      { text: 'Installation', link: '/installation' },
      {
        text: 'Utilities',
        items: [
          { text: 'API Request', link: '/api-request' },
          { text: 'Schema Validation', link: '/schema-validation' },
          { text: 'Auth Session', link: '/auth-session' },
          { text: 'Recurse (Polling)', link: '/recurse' },
          { text: 'Logging', link: '/log' },
          { text: 'Webhook Testing', link: '/webhook' },
          { text: 'File Utils', link: '/file-utils' },
          { text: 'Burn-in', link: '/burn-in' }
        ]
      },
      { text: 'Migration', link: '/migration' },
      {
        text: 'GitHub',
        link: 'https://github.com/muratkeremozcan/playwright-utils-python'
      }
    ],

    sidebar: [
      {
        text: 'Getting Started',
        items: [
          { text: 'Introduction', link: '/' },
          { text: 'Installation', link: '/installation' },
          { text: 'Migration', link: '/migration' },
          { text: 'Releasing', link: '/releasing' }
        ]
      },
      {
        text: 'Utilities',
        collapsed: false,
        items: [
          { text: 'API Request', link: '/api-request' },
          { text: 'Schema Validation', link: '/schema-validation' },
          { text: 'Auth Session', link: '/auth-session' },
          { text: 'Recurse (Polling)', link: '/recurse' },
          { text: 'Logging', link: '/log' },
          { text: 'Webhook Testing', link: '/webhook' },
          { text: 'File Utils', link: '/file-utils' },
          { text: 'Burn-in', link: '/burn-in' }
        ]
      }
    ],

    socialLinks: [
      {
        icon: 'github',
        link: 'https://github.com/muratkeremozcan/playwright-utils-python'
      }
    ],

    search: {
      provider: 'local'
    },

    editLink: {
      pattern:
        'https://github.com/muratkeremozcan/playwright-utils-python/edit/main/docs/:path',
      text: 'Edit this page on GitHub'
    },

    footer: {
      message: 'Released under the Apache 2.0 License.',
      copyright: 'Ported from @seontechnologies/playwright-utils.'
    }
  }
})
