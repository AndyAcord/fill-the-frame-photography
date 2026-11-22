import './globals.css';

export const metadata = {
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
  openGraph: {
    title: 'Fill The Frame Photography | Andrew Acord',
    description: 'Photographing Anything and Everything. Anywhere and Everywhere.',
    type: 'website',
    locale: 'en_US',
    siteName: 'Fill The Frame Photography',
  },
  icons: {
    icon: '/favicon.ico',
  },
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <head>
        <meta name="theme-color" content="#f5efe8" />
        <script
          dangerouslySetInnerHTML={{
            __html: `
              try {
                const storedTheme = localStorage.getItem('theme');
                if (storedTheme === 'dark') {
                  document.documentElement.classList.add('dark');
                } else {
                  document.documentElement.classList.remove('dark');
                }
              } catch (_) {}
            `,
          }}
        />
      </head>
      <body className="min-h-screen bg-clay-bg text-clay-text dark:bg-espresso-bg dark:text-espresso-text antialiased">
        {children}
      </body>
    </html>
  );
}
