import { useEffect, useState } from 'react'
import { Lock, Download, MessageSquare, Eye } from 'lucide-react'
import Editor from '@monaco-editor/react'
import type { ProblemLanguageSchema } from '../types/api'

interface SolutionsPanelProps {
  languages: ProblemLanguageSchema[]
  /** The editor's current language; the panel shows this solution first. */
  editorLanguage: string
  /** Languages whose solution the user already revealed on this problem. */
  unlockedLanguages: Set<string>
  onUnlock: (language: string) => void
  onLoadToEditor?: (code: string, language: string) => void
  onAskAI?: (solutionCode: string, language: string) => void
}

const LANGUAGE_NAMES: Record<string, string> = {
  python: 'Python',
  javascript: 'JavaScript',
  typescript: 'TypeScript',
  java: 'Java',
  cpp: 'C++',
  go: 'Go',
  rust: 'Rust',
}

const displayName = (lang: string) => LANGUAGE_NAMES[lang.toLowerCase()] || lang

export function SolutionsPanel({
  languages,
  editorLanguage,
  unlockedLanguages,
  onUnlock,
  onLoadToEditor,
  onAskAI,
}: SolutionsPanelProps) {
  const pickDefault = () =>
    languages.some(l => l.language === editorLanguage)
      ? editorLanguage
      : languages[0]?.language ?? null

  const [selected, setSelected] = useState<string | null>(pickDefault)

  // Follow the editor when its language changes
  useEffect(() => {
    setSelected(pickDefault())
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [editorLanguage, languages])

  if (languages.length === 0 || !selected) {
    return (
      <div className="h-full flex items-center justify-center text-gray-500">
        No solutions available for this problem
      </div>
    )
  }

  const solution = languages.find(l => l.language === selected)?.reference_solution ?? ''
  const isUnlocked = unlockedLanguages.has(selected)

  return (
    <div className="h-full flex flex-col overflow-hidden">
      {/* Header: language switcher + actions */}
      <div className="flex items-center justify-between gap-2 px-3 py-2 border-b border-gray-700">
        <div className="flex gap-1" role="tablist" aria-label="Solution language">
          {languages.map(lang => (
            <button
              key={lang.language}
              role="tab"
              aria-selected={selected === lang.language}
              onClick={() => setSelected(lang.language)}
              className={`flex items-center gap-1.5 px-3 py-1 text-sm rounded-md transition-colors ${
                selected === lang.language
                  ? 'bg-gray-700 text-gray-100'
                  : 'text-gray-400 hover:text-gray-200 hover:bg-gray-800'
              }`}
            >
              {!unlockedLanguages.has(lang.language) && <Lock className="w-3 h-3" />}
              {displayName(lang.language)}
            </button>
          ))}
        </div>

        {isUnlocked && (
          <div className="flex gap-2">
            {onLoadToEditor && (
              <button
                onClick={() => onLoadToEditor(solution, selected)}
                className="flex items-center gap-1.5 px-3 py-1 text-sm bg-gray-700 hover:bg-gray-600 text-white rounded-md transition-colors"
              >
                <Download className="w-4 h-4" />
                Load to Editor
              </button>
            )}
            {onAskAI && (
              <button
                onClick={() => onAskAI(solution, selected)}
                className="flex items-center gap-1.5 px-3 py-1 text-sm bg-purple-600 hover:bg-purple-700 text-white rounded-md transition-colors"
              >
                <MessageSquare className="w-4 h-4" />
                Ask AI
              </button>
            )}
          </div>
        )}
      </div>

      {/* Body: reveal gate or read-only viewer */}
      {isUnlocked ? (
        <div className="flex-1 min-h-0">
          <Editor
            height="100%"
            theme="vs-dark"
            language={selected}
            value={solution}
            options={{
              readOnly: true,
              domReadOnly: true,
              minimap: { enabled: false },
              fontSize: 14,
              lineNumbers: 'on',
              scrollBeyondLastLine: false,
              automaticLayout: true,
              tabSize: 4,
              wordWrap: 'on',
            }}
          />
        </div>
      ) : (
        <div className="flex-1 flex flex-col items-center justify-center gap-4 p-6 text-center">
          <Lock className="w-8 h-8 text-gray-500" />
          <div>
            <p className="text-gray-300">
              Reveal the <span className="text-cyan-400 font-semibold">{displayName(selected)}</span> reference solution?
            </p>
            <p className="text-gray-500 text-sm mt-1">
              Try solving the problem on your own first for the best learning experience.
            </p>
          </div>
          <button
            onClick={() => onUnlock(selected)}
            className="flex items-center gap-2 px-4 py-2 bg-cyan-600 hover:bg-cyan-700 text-gray-950 font-semibold rounded-lg transition-colors"
          >
            <Eye className="w-4 h-4" />
            Reveal solution
          </button>
        </div>
      )}
    </div>
  )
}
