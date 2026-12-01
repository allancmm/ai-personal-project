import { TriagedMessageList } from './TriagedMessageList'
import { TriageForm } from './TriageForm'

export const MessageTriagePage = () => (
  <main className='mx-auto flex max-w-3xl flex-col gap-10 px-6 py-12 text-slate-900'>
    <header className='flex flex-col gap-2'>
      <h1 className='text-2xl font-semibold'>Message triage</h1>
      <p className='text-sm text-slate-600'>
        Paste a customer text to see its intent, whether it is a heat case, and a reply the advisor can send.
      </p>
    </header>
    <TriageForm />
    <section className='flex flex-col gap-4'>
      <h2 className='text-lg font-semibold'>Recent messages</h2>
      <TriagedMessageList />
    </section>
  </main>
)
