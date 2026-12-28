import { switchUser } from "./actions";
import { isEngineer, type User } from "./current-user";

export function UserSwitcher({ users, currentUser }: { users: User[]; currentUser: User }) {
  const engineersFirst = users.toSorted((a, b) => Number(isEngineer(b)) - Number(isEngineer(a)));

  return (
    <div className="flex flex-wrap items-center gap-3">
      <span className="text-sm text-gray-300">{currentUser.name}</span>
      <form
        action={switchUser}
        role="group"
        aria-label="Demo role"
        className="flex gap-1 rounded-lg border border-gray-600 p-1"
      >
        {engineersFirst.map((user) => (
          <button
            key={user.id}
            name="userId"
            value={user.id}
            aria-pressed={user.id === currentUser.id}
            className="min-h-11 cursor-pointer rounded-md px-3.5 text-sm font-semibold text-gray-300 aria-pressed:bg-white aria-pressed:text-gray-900"
          >
            {isEngineer(user) ? "Engineer" : "Supervisor"}
          </button>
        ))}
      </form>
    </div>
  );
}
