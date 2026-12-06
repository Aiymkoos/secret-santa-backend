import { Link as LinkIcon } from '@phosphor-icons/react'
import QRCode from 'qrcode'
import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Button } from '../../components/ui/Button'
import { Input } from '../../components/ui/Input'
import { IconButton, TitleBlock, TopBar } from '../../components/ui/kit'
import { useI18n } from '../../i18n'
import { GroupGate } from './shared'
import { useGroup } from './helpers'

export default function GroupInvite() {
  const { t } = useI18n()
  const navigate = useNavigate()
  const state = useGroup()
  const [qr, setQr] = useState('')
  const [copied, setCopied] = useState(false)
  const group = state.data
  const link = group ? `${window.location.origin}/invite/${group.invite_code}` : ''

  useEffect(() => {
    if (!link) return
    QRCode.toDataURL(link, { margin: 0, width: 240, color: { dark: '#fffffff2', light: '#00000000' } }).then(setQr, () => {})
  }, [link])

  const gate = GroupGate({ state })
  if (gate || !group) return gate

  async function copy() {
    try {
      await navigator.clipboard.writeText(link)
      setCopied(true)
      window.setTimeout(() => setCopied(false), 2000)
    } catch {
      /* буфер обмена недоступен */
    }
  }

  return (
    <main className="screen">
      <div className="stack">
        <div className="stack__grow">
          <TopBar fallback={`/groups/${group.id}`} />
          <TitleBlock title={t('groupInvite.title')} />
          <div className="invite-card">
            <div className="invite-card__qr">{qr && <img src={qr} alt="QR" width={120} height={120} />}</div>
            <div className="invite-card__row">
              <Input label={t('groupInvite.code')} value={group.invite_code} readOnly hint={copied ? t('common.copied') : undefined} />
              <IconButton label={t('groupInvite.link.copy')} onClick={copy}>
                <LinkIcon size={22} />
              </IconButton>
            </div>
          </div>
        </div>
        <Button onClick={() => navigate(`/groups/${group.id}`, { replace: true })}>{t('common.done')}</Button>
      </div>
    </main>
  )
}
