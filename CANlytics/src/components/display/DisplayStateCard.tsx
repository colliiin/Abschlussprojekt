import "./DisplayStateCard.css";

type DisplayStateCardProps = {
  title: string;
  message: string;
  tone?: "default" | "error" | "info";
  actionLabel?: string;
  onAction?: () => void;
  showAnimatedLoader?: boolean;
};

const DisplayStateCard = ({
  title,
  message,
  tone = "default",
  actionLabel,
  onAction,
  showAnimatedLoader = false,
}: DisplayStateCardProps) => {
  return (
    <div
      className={`display-state-card display-state-card--${tone}${
        showAnimatedLoader ? " display-state-card--loading" : ""
      }`}
      role={tone === "error" ? "alert" : undefined}
    >
      {showAnimatedLoader && (
        <div className="display-state-card__loader" aria-hidden="true">
          <img
            src="/edag-logo-white.png"
            alt=""
            className="display-state-card__loader-logo"
          />
        </div>
      )}
      <h2>{title}</h2>
      <p>{message}</p>
      {actionLabel && onAction && (
        <button
          type="button"
          className="display-state-card__action"
          onClick={onAction}
        >
          {actionLabel}
        </button>
      )}
    </div>
  );
};

export default DisplayStateCard;
