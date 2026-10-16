import type { Business } from "./Admin";
export default function QRPanel({ business }: { business: Business }) {
  return (
    <section className="panel">
      <p className="eyebrow">READY FOR PRINT</p>
      <h2>A permanent link to this business.</h2>
      <p>
        The code points to this review page. Changing the Google destination
        will keep this QR working.
      </p>
      <img
        className="qr-preview"
        width={280}
        height={280}
        src={`/api/v1/admin/businesses/${business.id}/qr.png`}
        alt={`QR code for ${business.name}`}
      />
      <div className="actions">
        <a
          className="button"
          href={`/api/v1/admin/businesses/${business.id}/qr.png`}
          download
        >
          Download PNG
        </a>
        <a
          className="button secondary"
          href={`/api/v1/admin/businesses/${business.id}/qr.svg`}
          download
        >
          Download SVG
        </a>
        <a
          className="button secondary"
          href={`/r/${business.public_slug}`}
          target="_blank"
          rel="noopener noreferrer"
        >
          Open customer page ↗
        </a>
      </div>
      <p>
        Before printing in bulk, scan at 3 cm and 5 cm with both iOS and
        Android. Keep the white border intact.
      </p>
    </section>
  );
}
