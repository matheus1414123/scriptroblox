import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { useAuth } from '../contexts/AuthContext';
import { useNavigate } from 'react-router-dom';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Textarea } from '../components/ui/textarea';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Plus, Edit, Trash2, Eye, Download, Heart, MessageSquare } from 'lucide-react';
import { toast } from 'sonner';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '../components/ui/dialog';
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from '../components/ui/alert-dialog';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

export default function AdminDashboard() {
  const { user, getAuthHeaders } = useAuth();
  const navigate = useNavigate();
  const [posts, setPosts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showCreateDialog, setShowCreateDialog] = useState(false);
  const [editingPost, setEditingPost] = useState(null);
  const [deletePostId, setDeletePostId] = useState(null);

  // Form state
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [tags, setTags] = useState('');
  const [categories, setCategories] = useState('');
  const [youtubeUrl, setYoutubeUrl] = useState('');
  const [coverImage, setCoverImage] = useState(null);
  const [files, setFiles] = useState([]);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (!user?.is_admin) {
      navigate('/');
      return;
    }
    fetchPosts();
  }, [user]);

  const fetchPosts = async () => {
    try {
      const response = await axios.get(`${API}/posts?limit=100`);
      setPosts(response.data);
    } catch (error) {
      toast.error('Erro ao carregar posts');
    } finally {
      setLoading(false);
    }
  };

  const resetForm = () => {
    setTitle('');
    setDescription('');
    setTags('');
    setCategories('');
    setYoutubeUrl('');
    setCoverImage(null);
    setFiles([]);
    setEditingPost(null);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);

    try {
      const formData = new FormData();
      formData.append('title', title);
      formData.append('description', description);
      formData.append('tags', tags);
      formData.append('categories', categories);
      if (youtubeUrl) formData.append('youtube_url', youtubeUrl);
      if (coverImage) formData.append('cover_image', coverImage);
      
      Array.from(files).forEach((file) => {
        formData.append('files', file);
      });

      if (editingPost) {
        await axios.put(`${API}/posts/${editingPost.id}`, formData, {
          ...getAuthHeaders(),
          headers: {
            ...getAuthHeaders().headers,
            'Content-Type': 'multipart/form-data'
          }
        });
        toast.success('Post atualizado com sucesso!');
      } else {
        await axios.post(`${API}/posts`, formData, {
          ...getAuthHeaders(),
          headers: {
            ...getAuthHeaders().headers,
            'Content-Type': 'multipart/form-data'
          }
        });
        toast.success('Post criado com sucesso!');
      }

      setShowCreateDialog(false);
      resetForm();
      fetchPosts();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Erro ao salvar post');
    } finally {
      setSubmitting(false);
    }
  };

  const handleEdit = (post) => {
    setEditingPost(post);
    setTitle(post.title);
    setDescription(post.description);
    setTags(post.tags?.join(', ') || '');
    setCategories(post.categories?.join(', ') || '');
    setYoutubeUrl(post.youtube_url || '');
    setShowCreateDialog(true);
  };

  const handleDelete = async () => {
    try {
      await axios.delete(`${API}/posts/${deletePostId}`, getAuthHeaders());
      toast.success('Post excluído com sucesso!');
      setDeletePostId(null);
      fetchPosts();
    } catch (error) {
      toast.error('Erro ao excluir post');
    }
  };

  if (!user?.is_admin) return null;

  return (
    <div className="min-h-screen py-12 px-6" data-testid="admin-dashboard">
      <div className="max-w-7xl mx-auto">
        <div className="flex items-center justify-between mb-12">
          <div>
            <h1 className="text-4xl md:text-5xl font-heading font-bold tracking-tight mb-4" data-testid="admin-title">
              Painel <span className="text-[hsl(var(--brand-accent))]">Admin</span>
            </h1>
            <p className="text-lg text-muted-foreground">Gerencie seus posts</p>
          </div>
          <Dialog open={showCreateDialog} onOpenChange={setShowCreateDialog}>
            <DialogTrigger asChild>
              <Button
                onClick={() => {
                  resetForm();
                  setShowCreateDialog(true);
                }}
                className="bg-[hsl(var(--brand-accent))] hover:bg-[hsl(var(--brand-accent-hover))]"
                data-testid="create-post-btn"
              >
                <Plus className="h-4 w-4 mr-2" />
                Criar Post
              </Button>
            </DialogTrigger>
            <DialogContent className="max-w-2xl max-h-[90vh] overflow-y-auto">
              <DialogHeader>
                <DialogTitle data-testid="post-dialog-title">{editingPost ? 'Editar Post' : 'Criar Novo Post'}</DialogTitle>
                <DialogDescription>
                  {editingPost ? 'Edite as informações do post' : 'Preencha as informações para criar um novo post'}
                </DialogDescription>
              </DialogHeader>
              <form onSubmit={handleSubmit} className="space-y-6">
                <div className="space-y-2">
                  <Label htmlFor="title">Título *</Label>
                  <Input
                    id="title"
                    value={title}
                    onChange={(e) => setTitle(e.target.value)}
                    required
                    data-testid="post-title-input"
                  />
                </div>

                <div className="space-y-2">
                  <Label htmlFor="description">Descrição *</Label>
                  <Textarea
                    id="description"
                    value={description}
                    onChange={(e) => setDescription(e.target.value)}
                    required
                    rows={6}
                    data-testid="post-description-input"
                  />
                </div>

                <div className="space-y-2">
                  <Label htmlFor="tags">Tags (separadas por vírgula)</Label>
                  <Input
                    id="tags"
                    value={tags}
                    onChange={(e) => setTags(e.target.value)}
                    placeholder="javascript, tutorial, iniciante"
                    data-testid="post-tags-input"
                  />
                </div>

                <div className="space-y-2">
                  <Label htmlFor="categories">Categorias (separadas por vírgula)</Label>
                  <Input
                    id="categories"
                    value={categories}
                    onChange={(e) => setCategories(e.target.value)}
                    placeholder="Scripts, Tutoriais"
                    data-testid="post-categories-input"
                  />
                </div>

                <div className="space-y-2">
                  <Label htmlFor="youtube_url">URL do YouTube (opcional)</Label>
                  <Input
                    id="youtube_url"
                    value={youtubeUrl}
                    onChange={(e) => setYoutubeUrl(e.target.value)}
                    placeholder="https://www.youtube.com/watch?v=..."
                    data-testid="post-youtube-input"
                  />
                </div>

                <div className="space-y-2">
                  <Label htmlFor="cover_image">Imagem de Capa (todos os formatos)</Label>
                  <Input
                    id="cover_image"
                    type="file"
                    accept="image/*,.jpg,.jpeg,.png,.gif,.bmp,.webp,.svg,.ico"
                    onChange={(e) => setCoverImage(e.target.files[0])}
                    data-testid="post-cover-input"
                  />
                </div>

                {!editingPost && (
                  <div className="space-y-2">
                    <Label htmlFor="files">Arquivos (múltiplos)</Label>
                    <Input
                      id="files"
                      type="file"
                      multiple
                      onChange={(e) => setFiles(e.target.files)}
                      data-testid="post-files-input"
                    />
                    <p className="text-xs text-muted-foreground">
                      Você pode selecionar vários arquivos de uma vez
                    </p>
                  </div>
                )}

                <div className="flex justify-end space-x-2">
                  <Button
                    type="button"
                    variant="outline"
                    onClick={() => {
                      setShowCreateDialog(false);
                      resetForm();
                    }}
                    data-testid="cancel-post-btn"
                  >
                    Cancelar
                  </Button>
                  <Button
                    type="submit"
                    disabled={submitting}
                    className="bg-[hsl(var(--brand-accent))] hover:bg-[hsl(var(--brand-accent-hover))]"
                    data-testid="submit-post-btn"
                  >
                    {submitting ? 'Salvando...' : editingPost ? 'Atualizar' : 'Criar'}
                  </Button>
                </div>
              </form>
            </DialogContent>
          </Dialog>
        </div>

        {/* Posts Table */}
        {loading ? (
          <div className="space-y-4">
            {[...Array(5)].map((_, i) => (
              <div key={i} className="h-24 bg-muted animate-pulse rounded-xl" />
            ))}
          </div>
        ) : (
          <div className="space-y-4">
            {posts.map((post) => (
              <Card key={post.id} data-testid={`admin-post-${post.id}`}>
                <CardContent className="p-6">
                  <div className="flex items-start justify-between">
                    <div className="flex-1 space-y-3">
                      <div>
                        <h3 className="text-xl font-heading font-semibold mb-1" data-testid={`admin-post-title-${post.id}`}>
                          {post.title}
                        </h3>
                        <p className="text-sm text-muted-foreground line-clamp-2">
                          {post.description}
                        </p>
                      </div>

                      <div className="flex items-center space-x-6 text-sm text-muted-foreground">
                        <div className="flex items-center space-x-1" data-testid={`admin-post-views-${post.id}`}>
                          <Eye className="h-4 w-4" />
                          <span>{post.stats?.views || 0}</span>
                        </div>
                        <div className="flex items-center space-x-1" data-testid={`admin-post-downloads-${post.id}`}>
                          <Download className="h-4 w-4" />
                          <span>{post.stats?.downloads || 0}</span>
                        </div>
                        <div className="flex items-center space-x-1" data-testid={`admin-post-favorites-${post.id}`}>
                          <Heart className="h-4 w-4" />
                          <span>{post.stats?.favorites || 0}</span>
                        </div>
                        <div className="flex items-center space-x-1" data-testid={`admin-post-comments-${post.id}`}>
                          <MessageSquare className="h-4 w-4" />
                          <span>{post.stats?.comments || 0}</span>
                        </div>
                      </div>

                      {post.tags && post.tags.length > 0 && (
                        <div className="flex flex-wrap gap-2">
                          {post.tags.map((tag, index) => (
                            <span
                              key={index}
                              className="text-xs px-2 py-1 bg-secondary rounded-md text-secondary-foreground"
                            >
                              {tag}
                            </span>
                          ))}
                        </div>
                      )}
                    </div>

                    <div className="flex items-center space-x-2 ml-4">
                      <Button
                        variant="outline"
                        size="icon"
                        onClick={() => navigate(`/post/${post.id}`)}
                        data-testid={`view-post-btn-${post.id}`}
                      >
                        <Eye className="h-4 w-4" />
                      </Button>
                      <Button
                        variant="outline"
                        size="icon"
                        onClick={() => handleEdit(post)}
                        data-testid={`edit-post-btn-${post.id}`}
                      >
                        <Edit className="h-4 w-4" />
                      </Button>
                      <Button
                        variant="outline"
                        size="icon"
                        onClick={() => setDeletePostId(post.id)}
                        data-testid={`delete-post-btn-${post.id}`}
                      >
                        <Trash2 className="h-4 w-4" />
                      </Button>
                    </div>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        )}

        {/* Delete Confirmation Dialog */}
        <AlertDialog open={!!deletePostId} onOpenChange={() => setDeletePostId(null)}>
          <AlertDialogContent>
            <AlertDialogHeader>
              <AlertDialogTitle>Tem certeza?</AlertDialogTitle>
              <AlertDialogDescription>
                Esta ação não pode ser desfeita. O post será permanentemente excluído.
              </AlertDialogDescription>
            </AlertDialogHeader>
            <AlertDialogFooter>
              <AlertDialogCancel data-testid="cancel-delete-btn">Cancelar</AlertDialogCancel>
              <AlertDialogAction onClick={handleDelete} data-testid="confirm-delete-btn">
                Excluir
              </AlertDialogAction>
            </AlertDialogFooter>
          </AlertDialogContent>
        </AlertDialog>
      </div>
    </div>
  );
}