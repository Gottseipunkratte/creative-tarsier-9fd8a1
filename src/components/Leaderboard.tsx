import React, { useEffect, useState } from 'react';
import { motion, AnimatePresence } from 'motion/react';
import { Trophy, X, Medal } from 'lucide-react';
import { db, onSnapshot, handleFirestoreError, OperationType } from '../firebase';
import { collection, query, orderBy, limit } from 'firebase/firestore';

interface LeaderboardEntry {
  userId: string;
  displayName: string;
  photoURL?: string;
  score: number;
}

interface LeaderboardProps {
  onClose: () => void;
}

const Leaderboard: React.FC<LeaderboardProps> = ({ onClose }) => {
  const [entries, setEntries] = useState<LeaderboardEntry[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const currentMonth = new Date().toISOString().slice(0, 7);
    const q = query(
      collection(db, 'leaderboards', 'monthly', currentMonth),
      orderBy('score', 'desc'),
      limit(10)
    );

    const unsubscribe = onSnapshot(q, (snapshot) => {
      const data = snapshot.docs.map(doc => ({
        userId: doc.id,
        ...doc.data()
      })) as LeaderboardEntry[];
      setEntries(data);
      setLoading(false);
    }, (error) => {
      handleFirestoreError(error, OperationType.LIST, 'leaderboards/monthly');
      setLoading(false);
    });

    return () => unsubscribe();
  }, []);

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, y: 20 }}
      className="absolute inset-0 z-50 bg-zinc-950/95 backdrop-blur-xl flex flex-col p-8"
    >
      <div className="flex justify-between items-center mb-8">
        <div className="flex items-center gap-3">
          <Trophy className="w-8 h-8 text-yellow-400" />
          <div>
            <h2 className="font-display text-4xl text-white">BESTENLISTE</h2>
            <p className="text-zinc-500 text-[10px] uppercase tracking-widest">
              {new Date().toLocaleDateString('de-DE', { month: 'long', year: 'numeric' })}
            </p>
          </div>
        </div>
        <button
          onClick={onClose}
          className="p-2 hover:bg-white/10 rounded-full transition-colors"
        >
          <X className="w-8 h-8 text-white" />
        </button>
      </div>

      <div className="flex-1 overflow-y-auto custom-scrollbar">
        {loading ? (
          <div className="flex items-center justify-center h-full">
            <div className="w-8 h-8 border-4 border-yellow-400 border-t-transparent rounded-full animate-spin" />
          </div>
        ) : entries.length > 0 ? (
          <div className="flex flex-col gap-3">
            {entries.map((entry, index) => (
              <motion.div
                key={entry.userId}
                initial={{ opacity: 0, x: -20 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: index * 0.05 }}
                className={`flex items-center gap-4 p-4 rounded-2xl border ${
                  index === 0 ? 'bg-yellow-400/10 border-yellow-400/30' : 
                  index === 1 ? 'bg-zinc-300/10 border-zinc-300/30' :
                  index === 2 ? 'bg-orange-400/10 border-orange-400/30' :
                  'bg-white/5 border-white/10'
                }`}
              >
                <div className="w-8 font-display text-2xl text-center">
                  {index < 3 ? (
                    <Medal className={`w-6 h-6 mx-auto ${
                      index === 0 ? 'text-yellow-400' : 
                      index === 1 ? 'text-zinc-300' : 
                      'text-orange-400'
                    }`} />
                  ) : (
                    <span className="text-zinc-500">{index + 1}</span>
                  )}
                </div>

                <div className="w-12 h-12 rounded-full overflow-hidden border border-white/20 bg-zinc-800 flex-shrink-0">
                  {entry.photoURL ? (
                    <img src={entry.photoURL} alt={entry.displayName} className="w-full h-full object-cover" referrerPolicy="no-referrer" />
                  ) : (
                    <div className="w-full h-full flex items-center justify-center text-zinc-500 font-bold">
                      {entry.displayName.charAt(0).toUpperCase()}
                    </div>
                  )}
                </div>

                <div className="flex-1">
                  <div className="text-white font-medium truncate max-w-[150px]">
                    {entry.displayName}
                  </div>
                </div>

                <div className="font-display text-2xl text-yellow-400">
                  {entry.score}
                </div>
              </motion.div>
            ))}
          </div>
        ) : (
          <div className="flex flex-col items-center justify-center h-full text-zinc-500 italic">
            Noch keine Einträge... Sei der Erste!
          </div>
        )}
      </div>

      <div className="mt-8 text-center text-zinc-500 text-xs uppercase tracking-widest">
        Die Liste wird jeden Monat zurückgesetzt
      </div>
    </motion.div>
  );
};

export default Leaderboard;
