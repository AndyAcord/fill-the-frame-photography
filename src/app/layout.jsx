import './globals.css';

export const metadata = {
  metadataBase: new URL('https://filltheframephotography.org'),
  title: 'Fill The Frame Photography | Andrew Acord',
  description: 'Photographing Anything and Everything. Anywhere and Everywhere. Fine art landscapes, wildlife, portraits, and macro photography by Andrew Acord.',
  keywords: [
    'Fill The Frame Photography',
    'Andrew Acord',
    'landscape photography',
    'wildlife photography',
    'fine art photography',
    'macro photography',
  ],
  authors: [{ name: 'Andrew Acord' }],
  creator: 'Fill The Frame Photography',
  alternates: {
    canonical: 'https://filltheframephotography.org',
  },
  openGraph: {
    title: 'Fill The Frame Photography | Andrew Acord',
    description: 'Photographing Anything and Everything. Anywhere and Everywhere. Fine art landscapes, wildlife, portraits, and macro photography by Andrew Acord.',
    url: 'https://filltheframephotography.org',
    siteName: 'Fill The Frame Photography',
    locale: 'en_US',
    type: 'website',
  },
  twitter: {
    card: 'summary_large_image',
    title: 'Fill The Frame Photography | Andrew Acord',
    description: 'Photographing Anything and Everything. Anywhere and Everywhere. Fine art landscapes, wildlife, portraits, and macro photography by Andrew Acord.',
    creator: '@acordandrew',
  },
};

export const viewport = {
  width: 'device-width',
  initialScale: 1,
  viewportFit: 'cover',
  themeColor: '#231a15',
};

export default function RootLayout({ children }) {
  return (
    <html lang="en" className="dark">
      <head>
        <link rel="manifest" href="/manifest.json" />
        <link rel="icon" href="/favicon.ico" />
        <link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png" />
        <meta name="apple-mobile-web-app-capable" content="yes" />
        <meta name="apple-mobile-web-app-status-bar-style" content="black-translucent" />
        <meta name="apple-mobile-web-app-title" content="Fill The Frame" />
        <meta name="mobile-web-app-capable" content="yes" />
        <script
          dangerouslySetInnerHTML={{
            __html: `
              try {
                const storedTheme = localStorage.getItem('theme');
                if (storedTheme === 'light') {
                  document.documentElement.classList.remove('dark');
                  document.documentElement.classList.add('light');
                } else {
                  document.documentElement.classList.add('dark');
                  document.documentElement.classList.remove('light');
                }
              } catch (_) {
                document.documentElement.classList.add('dark');
              }
            `,
          }}
        />
      </head>
      <body className="min-h-screen bg-espresso-bg text-espresso-text antialiased">
        {children}
      </body>
    </html>
  );
}
