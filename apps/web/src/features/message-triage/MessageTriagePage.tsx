import { TriagedMessageList } from './TriagedMessageList'
import { TriageForm } from './TriageForm'

export const MessageTriagePage = () => (
  <main className='mx-auto grid max-w-6xl gap-10 px-4 py-10 sm:px-8 lg:grid-cols-[22rem_minmax(0,1fr)] lg:gap-14 lg:py-14'>
    <div className='flex flex-col gap-8 lg:sticky lg:top-14 lg:self-start'>
      <header className='flex flex-col gap-3'>
        <h1 className='font-display text-4xl font-bold leading-none tracking-tight'>Message triage</h1>
        <p className='max-w-prose text-[0.95rem] leading-relaxed text-graphite'>
          Paste a client’s text to see what they want, whether it is a heat case, and a reply you can send.
        </p>
      </header>
      <TriageForm />
    </div>
    <section aria-labelledby='queue-heading' className='flex min-w-0 flex-col gap-4'>
      <div className='flex flex-col gap-1 border-b-2 sm:flex-row sm:items-baseline sm:justify-between sm:gap-4 border-ink pb-2'>
        <h2 id='queue-heading' className='font-display text-2xl font-semibold'>
          Recent messages
        </h2>
        <p className='text-sm text-graphite'>Heat cases first, then newest</p>
      </div>
      <TriagedMessageList />
    </section>
  </main>
)
