import React from 'react'
import ReactDOM from 'react-dom/client'
import './styles.css'

function App() {
  return (
    <main className="page">
      <h1>PHC ReportReady</h1>
      <p>Ready to hear Marathi, Hindi or English.</p>
      <button className="start">Start Call</button>
    </main>
  )
}
ReactDOM.createRoot(document.getElementById('root')!).render(<React.StrictMode><App /></React.StrictMode>)
