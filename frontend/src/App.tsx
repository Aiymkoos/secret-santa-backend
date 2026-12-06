import { Navigate, Route, Routes } from 'react-router-dom'
import DevScreens from './pages/DevScreens'
import ForgotPassword from './pages/ForgotPassword'
import ForgotSent from './pages/ForgotSent'
import Invite from './pages/Invite'
import Login from './pages/Login'
import Profile from './pages/Profile'
import Register from './pages/Register'
import Welcome from './pages/Welcome'
import GroupsList from './pages/groups/GroupsList'
import { CreateGroup, EditGroup } from './pages/groups/GroupForm'
import GroupInvite from './pages/groups/GroupInvite'
import JoinByCode from './pages/groups/JoinByCode'
import GroupView from './pages/groups/GroupView'
import GroupSettings from './pages/groups/GroupSettings'
import GroupMembers from './pages/groups/GroupMembers'
import MemberCard from './pages/groups/MemberCard'
import Wishlist from './pages/wishlist/Wishlist'
import { EditWishItem, NewWishItem } from './pages/wishlist/WishItemForm'
import AboutForm from './pages/wishlist/AboutForm'
import AvoidForm from './pages/wishlist/AvoidForm'
import DrawFlow from './pages/draw/DrawFlow'
import { RecipientCard } from './pages/recipient/Recipient'
import RecipientWishlist from './pages/recipient/RecipientWishlist'
import { ChatGiver, ChatRecipient } from './pages/chat/Chat'
import MyStatus from './pages/status/MyStatus'
import GroupProgress from './pages/status/GroupProgress'
import Reveal from './pages/reveal/Reveal'
import RevealList from './pages/reveal/RevealList'
import RevealPair from './pages/reveal/RevealPair'
import Thanks from './pages/reveal/Thanks'
import Settings from './pages/settings/Settings'
import EditProfile from './pages/settings/EditProfile'
import Notifications from './pages/settings/Notifications'
import LanguagePage from './pages/settings/LanguagePage'
import DeleteAccount from './pages/settings/DeleteAccount'
import Ideas from './pages/bonus/Ideas'
import { DeliveryAddressPage, SendGift } from './pages/bonus/Delivery'
import { PoolCreate, PoolProgress } from './pages/bonus/Pool'
import { ImportPreview, ImportStart } from './pages/bonus/Import'
import NotificationsFeed from './pages/bonus/Notifications'
import { TelegramBot, TelegramInvite, TelegramStart } from './pages/bonus/Telegram'
import { LoadingScreen, OfflinePage, ServerErrorPage } from './pages/system/States'
import Exclusions from './pages/draw/Exclusions'
import './pages/pages.css'

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Welcome />} />
      <Route path="/register" element={<Register />} />
      <Route path="/login" element={<Login />} />
      <Route path="/forgot" element={<ForgotPassword />} />
      <Route path="/forgot/sent" element={<ForgotSent />} />
      <Route path="/profile" element={<Profile />} />
      <Route path="/invite/:code" element={<Invite />} />
      {import.meta.env.DEV && <Route path="/dev" element={<DevScreens />} />}
      <Route path="/groups" element={<GroupsList />} />
      <Route path="/groups/new" element={<CreateGroup />} />
      <Route path="/groups/join" element={<JoinByCode />} />
      <Route path="/groups/:id" element={<GroupView />} />
      <Route path="/groups/:id/invite" element={<GroupInvite />} />
      <Route path="/groups/:id/settings" element={<GroupSettings />} />
      <Route path="/groups/:id/edit" element={<EditGroup />} />
      <Route path="/groups/:id/members" element={<GroupMembers />} />
      <Route path="/groups/:id/members/:uid" element={<MemberCard />} />
      <Route path="/groups/:id/wishlist" element={<Wishlist />} />
      <Route path="/groups/:id/wishlist/new" element={<NewWishItem />} />
      <Route path="/groups/:id/wishlist/avoid" element={<AvoidForm />} />
      <Route path="/groups/:id/wishlist/about" element={<AboutForm />} />
      <Route path="/groups/:id/wishlist/:itemId" element={<EditWishItem />} />
      <Route path="/groups/:id/recipient" element={<RecipientCard />} />
      <Route path="/groups/:id/recipient/bought" element={<RecipientCard confirm />} />
      <Route path="/groups/:id/recipient/wishlist" element={<RecipientWishlist />} />
      <Route path="/groups/:id/chat" element={<ChatGiver />} />
      <Route path="/groups/:id/chat/santa" element={<ChatRecipient />} />
      <Route path="/groups/:id/status" element={<MyStatus />} />
      <Route path="/groups/:id/status/confirm" element={<MyStatus confirm />} />
      <Route path="/groups/:id/progress" element={<GroupProgress />} />
      <Route path="/groups/:id/reveal" element={<Reveal />} />
      <Route path="/groups/:id/reveal/list" element={<RevealList />} />
      <Route path="/groups/:id/reveal/pair/:pairId" element={<RevealPair />} />
      <Route path="/groups/:id/reveal/thanks" element={<Thanks />} />
      <Route path="/settings" element={<Settings />} />
      <Route path="/settings/profile" element={<EditProfile />} />
      <Route path="/settings/notifications" element={<Notifications />} />
      <Route path="/settings/language" element={<LanguagePage />} />
      <Route path="/settings/delete" element={<DeleteAccount />} />
      <Route path="/system/offline" element={<OfflinePage />} />
      <Route path="/system/error" element={<ServerErrorPage />} />
      <Route path="/system/loading" element={<LoadingScreen />} />
      <Route path="/groups/:id/ideas" element={<Ideas />} />
      <Route path="/groups/:id/delivery" element={<DeliveryAddressPage />} />
      <Route path="/groups/:id/delivery/send" element={<SendGift />} />
      <Route path="/groups/:id/pool" element={<PoolProgress />} />
      <Route path="/groups/:id/pool/new" element={<PoolCreate />} />
      <Route path="/groups/:id/import" element={<ImportStart />} />
      <Route path="/groups/:id/import/preview" element={<ImportPreview />} />
      <Route path="/notifications" element={<NotificationsFeed />} />
      <Route path="/telegram" element={<TelegramStart />} />
      <Route path="/telegram/bot" element={<TelegramBot />} />
      <Route path="/telegram/invite" element={<TelegramInvite />} />
      <Route path="/groups/:id/draw" element={<DrawFlow />} />
      <Route path="/groups/:id/draw/exclusions" element={<Exclusions />} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
