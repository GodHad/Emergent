import React, { useState } from 'react';
import { Dialog, DialogContent } from '@/components/ui/dialog';
import { CHAT } from '@/constants/testIds';
import { AudioPostPlayer } from './AudioPostPlayer';
import { timeLinesForPost } from '@/lib/formatTimes';

const MediaThumbnail = ({ item, onOpen }) => {
  if (item.kind === 'image') {
    return (
      <button
        type="button"
        className="bubble-media__item"
        onClick={onOpen}
        data-testid={CHAT.postMediaOpen}
        aria-label="Open image"
      >
        <img src={item.data_url} alt={item.name || 'image'} data-testid={CHAT.postImage} />
      </button>
    );
  }
  return (
    <button
      type="button"
      className="bubble-media__item"
      onClick={onOpen}
      data-testid={CHAT.postMediaOpen}
      aria-label="Open video"
    >
      <video src={item.data_url} muted playsInline preload="metadata" data-testid={CHAT.postVideo} />
    </button>
  );
};

export const ChatBubble = ({ post, isMine, isGlowing }) => {
  const [openMedia, setOpenMedia] = useState(null);

  const text = post.text || '';
  const translation = post.translation || '';
  const hasMedia = Array.isArray(post.media) && post.media.length > 0;
  const hasAudio = !!post.audio;

  const [topTime, bottomTime] = timeLinesForPost(post);

  return (
    <li
      className={`chat-row ${isMine ? 'chat-row--mine' : 'chat-row--theirs'}`}
      data-testid={CHAT.postBubble}
    >
      <article
        className={`bubble ${isMine ? 'bubble--mine' : 'bubble--theirs'} ${isGlowing ? 'bubble--glow' : ''}`.trim()}
      >
        <div className="bubble-content">
          {hasMedia && (
            <div className="bubble-media">
              {post.media.map((m, i) => (
                <MediaThumbnail key={i} item={m} onOpen={() => setOpenMedia(m)} />
              ))}
            </div>
          )}

          {hasAudio && <AudioPostPlayer audio={post.audio} />}

          {text && (
            <div data-testid={CHAT.postText} className="bubble-original">
              {text}
            </div>
          )}

          {text && translation && (
            <hr className="bubble-divider" data-testid={CHAT.postDivider} />
          )}

          {translation && (
            <div data-testid={CHAT.postTranslation} className="bubble-translation">
              {translation}
            </div>
          )}
        </div>

        <div className="bubble-times" data-testid={CHAT.bubbleTimes}>
          <span className="bubble-times__line" data-testid={CHAT.bubbleTimeLine}>
            {topTime}
          </span>
          <span className="bubble-times__line" data-testid={CHAT.bubbleTimeLine}>
            {bottomTime}
          </span>
        </div>
      </article>

      <Dialog open={!!openMedia} onOpenChange={(v) => !v && setOpenMedia(null)}>
        <DialogContent
          className="media-dialog__content p-0 border-0"
          data-testid={CHAT.postMediaDialog}
        >
          {openMedia?.kind === 'image' ? (
            <img src={openMedia.data_url} alt={openMedia.name || 'media'} />
          ) : openMedia?.kind === 'video' ? (
            <video src={openMedia.data_url} controls autoPlay>
              <track kind="captions" />
            </video>
          ) : null}
        </DialogContent>
      </Dialog>
    </li>
  );
};
