import { useState } from "react";
import Usersui from "./components/Usersui";

function App() {
  return (
    <div className="w-full min-h-dvh bg-gray-950 text-white flex flex-col">

      <main className="flex-1 w-full max-w-7xl mx-auto p-6">
        <Usersui/>
      </main>
    </div>
  );
}

export default App;
