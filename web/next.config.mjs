import createNextIntlPlugin from 'next-intl/plugin';

const withNextIntl = createNextIntlPlugin();

const nextConfig = {
  experimental: {
    typedRoutes: false
  }
};

export default withNextIntl(nextConfig);
