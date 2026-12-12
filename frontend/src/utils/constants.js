export const STORAGE_KEYS = {
  ACCESS_TOKEN: 'rematrix_access_token',
  REFRESH_TOKEN: 'rematrix_refresh_token',
  USER: 'rematrix_user',
};

export const USER_ROLES = {
  CUSTOMER: 'customer',
  COLLECTING_AGENT: 'collecting_agent',
  RECYCLER: 'recycler',
  ADMINISTRATOR: 'administrator',
};

export const ROUTES = {
  HOME: '/',
  DASHBOARD: '/dashboard',
  DASHBOARD_AGENT: '/dashboard/agent',
  DASHBOARD_RECYCLER: '/dashboard/recycler',
  DASHBOARD_ADMIN: '/dashboard/admin',
  CUSTOMER_PICKUP: '/customer/pickup-request',
  CUSTOMER_UPLOAD: '/customer/upload',
  CUSTOMER_ANALYSIS: '/customer/analysis',
  CUSTOMER_REUSABILITY: '/customer/reusability',
  CUSTOMER_RECOVERY_VALUE: '/customer/recovery-value',
  CUSTOMER_RECOMMENDATIONS: '/customer/recommendations',
  CUSTOMER_RECYCLERS: '/customer/recyclers',
  CUSTOMER_COLLECTIONS: '/customer/collections',
  CUSTOMER_HISTORY: '/customer/history',
  ANALYZER: '/analyzer',
  COMPONENTS: '/components',
  RECOVERY: '/recovery',
  LOGIN: '/login',
  LOGIN_CUSTOMER: '/login/customer',
  LOGIN_AGENT: '/login/agent',
  LOGIN_RECYCLER: '/login/recycler',
  LOGIN_ADMIN: '/login/admin',
  REGISTER: '/register',
  REGISTER_CUSTOMER: '/register/customer',
  REGISTER_AGENT: '/register/agent',
  REGISTER_RECYCLER: '/register/recycler',
  FORGOT_PASSWORD: '/forgot-password',
  PROFILE: '/profile',
  VERIFICATION_PENDING: '/verification-pending',
};

export const ROLE_META = {
  customer: {
    label: 'Customer',
    homeRoute: ROUTES.DASHBOARD,
    loginRoute: ROUTES.LOGIN_CUSTOMER,
    registerRoute: ROUTES.REGISTER_CUSTOMER,
  },
  collecting_agent: {
    label: 'Collecting Agent',
    homeRoute: ROUTES.DASHBOARD_AGENT,
    loginRoute: ROUTES.LOGIN_AGENT,
    registerRoute: ROUTES.REGISTER_AGENT,
  },
  recycler: {
    label: 'Recycler',
    homeRoute: ROUTES.DASHBOARD_RECYCLER,
    loginRoute: ROUTES.LOGIN_RECYCLER,
    registerRoute: ROUTES.REGISTER_RECYCLER,
  },
  administrator: {
    label: 'Administrator',
    homeRoute: ROUTES.DASHBOARD_ADMIN,
    loginRoute: ROUTES.LOGIN_ADMIN,
    registerRoute: null,
  },
};

export function getRoleHomeRoute(user) {
  if (!user) return ROUTES.LOGIN;
  if (
    (user.role === USER_ROLES.COLLECTING_AGENT || user.role === USER_ROLES.RECYCLER) &&
    user.verification_status !== 'VERIFIED'
  ) {
    return ROUTES.VERIFICATION_PENDING;
  }
  return ROLE_META[user.role]?.homeRoute || ROUTES.DASHBOARD;
}

export const DISPOSITION_META = {
  DIRECT_REUSE: {
    label: 'Direct Reuse',
    tone: 'success',
    description: 'Passed visual & electrical criteria; ready for direct recovery.',
  },
  REFURBISH: {
    label: 'Refurbish / Test',
    tone: 'warning',
    description: 'Minor oxidation or pin stress; requires cleaning and bench validation.',
  },
  MATERIAL_RECYCLE: {
    label: 'Material Recycle',
    tone: 'danger',
    description: 'High thermal/physical degradation; route to precious-metal recovery.',
  },
};

export const EWASTE_IMAGE_CATEGORIES = [
  'Desktop computers',
  'Laptops',
  'Motherboards',
  'RAM',
  'Processors',
  'Circuit boards',
  'Mobile phones',
  'Chargers',
  'Power supplies',
  'Other electronic waste',
];

export const ALLOWED_IMAGE_EXTENSIONS = ['.jpg', '.jpeg', '.png', '.webp'];
export const ALLOWED_IMAGE_MIME_TYPES = ['image/jpeg', 'image/png', 'image/webp'];
export const MAX_IMAGE_UPLOAD_MB = 20;
export const MAX_IMAGE_UPLOAD_BYTES = MAX_IMAGE_UPLOAD_MB * 1024 * 1024;

export const EWASTE_CATEGORIES = [
  'Printed Circuit Boards (PCBs)',
  'ICs & Microprocessors',
  'Power Electronics & MOSFETs',
  'Capacitors & Passive Components',
  'Consumer & Enterprise Logic Boards',
  'SMPS & Industrial Power Units',
  'Precious Metal Recovery Scrap',
];

export const COMPONENT_CATEGORIES = [
  'RAM',
  'CPU',
  'Motherboard',
  'Capacitor',
  'Resistor',
  'Circuit board',
  'Power supply component',
  'Storage device',
  'Connector',
  'Electronic cable',
];

export const RECYCLING_SERVICES = [
  'Component Harvesting',
  'Refurbishment & Re-Testing',
  'PCB Precious Metal Recovery',
  'Automated Sorting & Shredding',
  'Certified Data Sanitization',
  'Hazardous Capacitor & Battery Handling',
];

export const RECOVERY_REQUIREMENTS = [
  'Direct Component Reuse',
  'Refurbishment & Repair',
  'Precious Metal Recovery',
  'Hazardous Material Containment',
  'Bulk E-Waste Recycling',
];

export const DELIVERY_STATUS_META = {
  PENDING: { label: 'Pending Review', tone: 'neutral' },
  MATCHED: { label: 'Matched to Recycler', tone: 'info' },
  ACCEPTED: { label: 'Accepted by Recycler', tone: 'info' },
  IN_TRANSIT: { label: 'In Transit', tone: 'warning' },
  RECEIVED: { label: 'Received at Facility', tone: 'info' },
  PROCESSING: { label: 'Recycling / Processing', tone: 'warning' },
  COMPLETED: { label: 'Recovery Completed', tone: 'success' },
  REJECTED: { label: 'Declined', tone: 'danger' },
  CANCELLED: { label: 'Cancelled', tone: 'neutral' },
};
