import type { Dictionary } from './ru'

export const en: Partial<Dictionary> = {
  'common.back': 'Back',
  'common.networkError': 'Cannot reach the server. Check your connection and try again.',
  'common.unknownError': 'Something went wrong. Please try again.',

  'welcome.title': 'Welcome to\nSecret Santa',
  'welcome.subtitle': 'Create a group, find out who to gift and chat anonymously',
  'welcome.start': 'Get started',

  'auth.haveAccount': 'Already have an account?',
  'auth.login': 'Log in',
  'auth.noAccount': 'No account yet?',
  'auth.createAccount': 'Create account',
  'auth.or': 'or',
  'auth.telegram': 'Continue with Telegram',
  'auth.telegram.unavailable': 'Telegram login works inside the bot. Please log in with email.',

  'auth.register.title': 'Create account',
  'auth.login.title': 'Log in to your account',

  'field.name': 'Name',
  'field.name.placeholder': 'How others will see you',
  'field.email': 'Email',
  'field.email.placeholder': 'name@gmail.com',
  'field.password': 'Password',
  'field.password.placeholder': 'At least 8 characters',
  'field.password.show': 'Show password',
  'field.password.hide': 'Hide password',
  'field.forgot': 'Forgot password?',

  'error.name.required': 'Enter your name',
  'error.email.invalid': 'Check your email: it should look like name@gmail.com',
  'error.password.short': 'Password must be at least 8 characters',
  'error.email.taken': 'This email is already registered.',
  'error.email.takenAction': 'Log in?',
  'error.password.wrong': 'Wrong password.',
  'error.password.wrongAction': 'Forgot password?',

  'profile.title': 'Your profile',
  'profile.language': 'Language',
  'profile.continue': 'Continue',
  'profile.avatar.change': 'Change photo',
  'profile.saveError': 'Could not save your profile. Please try again.',

  'forgot.title': 'Password recovery',
  'forgot.subtitle': 'Enter your email and we will send you a reset link.',
  'forgot.send': 'Send link',
  'forgot.unavailable': 'Password recovery is not available on the server yet.',

  'sent.title': 'Check your email',
  'sent.text': 'We sent a password reset link to',
  'sent.backToLogin': 'Back to log in',
  'sent.resend': 'Send the link again',
  'sent.resent': 'Link sent',

  'invite.title': 'You are invited to “{name}”',
  'invite.organizer': 'Organizer: {name}',
  'invite.members.one': '{count} member',
  'invite.members.few': '{count} members',
  'invite.members.many': '{count} members',
  'invite.exchange': 'Gift exchange on {date}',
  'invite.joinLogin': 'Log in and join',
  'invite.join': 'Join the group',
  'invite.joinError': 'Could not join the group. Please try again.',
  'invite.loading': 'Loading the invitation…',

  'invalid.title': 'Link is not valid',
  'invalid.text': 'The invitation may have expired or the organizer turned it off. Ask them to send a new link.',
  'invalid.home': 'Back to start',

  'groups.title': 'My groups',
  'soon': 'This screen is still in progress',
}
